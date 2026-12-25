/* Health Micro-Insights — Browser UI Controller (100% Client-Side)
 * Copyright (c) 2026 Mehmet Said Gözel (@medtoai). All Rights Reserved.
 */
(function () {
  "use strict";

  const CONSENT_KEY = "hmi_consent_version";
  const CONSENT_VERSION = "2026-01-noncommercial-v1";
  const LANG_KEY = "hmi_lang";

  const state = {
    lang: localStorage.getItem(LANG_KEY) || "TR",
    i18n: null,
    datasets: null,
    lastPediatric: null,
    lastPediatricAhbs: "",
    lastBmi: null,
    lastSleep: null,
    lastWater: null,
  };

  const $ = (id) => document.getElementById(id);

  function tr(lang, key, kwargs = {}) {
    const bundle = (state.i18n && (state.i18n[lang] || state.i18n.EN)) || {};
    let tmpl = bundle[key] ?? (state.i18n && state.i18n.EN && state.i18n.EN[key]) ?? key;
    return tmpl.replace(/\{([a-zA-Z0-9_]+)(?::([^}]+))?\}/g, (_m, k, fmt) => {
      if (!(k in kwargs)) return _m;
      const val = kwargs[k];
      if (!fmt) return String(val);
      if (typeof val === "number") {
        const sign = fmt.startsWith("+") ? (val >= 0 ? "+" : "") : "";
        const m = fmt.match(/\.(\d+)f/);
        const numStr = m ? val.toFixed(Number(m[1])) : String(val);
        return sign + numStr;
      }
      return String(val);
    });
  }

  function parseFloatFlexible(raw, fieldKey) {
    const cleaned = String(raw || "").trim().replace(",", ".");
    if (!cleaned) {
      throw new HMIEngine.ValidationError("err_required", "", { field: tr(state.lang, fieldKey) });
    }
    const num = Number(cleaned);
    if (!Number.isFinite(num)) {
      throw new HMIEngine.ValidationError("err_invalid_number", "", { field: tr(state.lang, fieldKey) });
    }
    return num;
  }

  function parseOptionalFloat(raw, fieldKey) {
    const cleaned = String(raw || "").trim().replace(",", ".");
    if (!cleaned) return null;
    const num = Number(cleaned);
    if (!Number.isFinite(num)) {
      throw new HMIEngine.ValidationError("err_invalid_number", "", { field: tr(state.lang, fieldKey) });
    }
    return num;
  }

  function formatError(err) {
    if (err instanceof HMIEngine.ValidationError) {
      return tr(state.lang, err.code, err.params || {});
    }
    return String(err && err.message ? err.message : err);
  }

  function setBadge(el, text, severity) {
    if (!text) {
      el.className = "badge hidden";
      el.textContent = "";
      return;
    }
    el.className = `badge ${severity || "info"}`;
    el.textContent = text;
  }

  function showError(id, msg) {
    const el = $(id);
    if (!msg) {
      el.classList.add("hidden");
      el.textContent = "";
    } else {
      el.classList.remove("hidden");
      el.textContent = msg;
    }
  }

  function fmtPercentile(p) {
    if (p < 0.1) return "<0.1";
    if (p > 99.9) return ">99.9";
    return p.toFixed(1);
  }

  function fmtSigned(n) {
    return (n >= 0 ? "+" : "") + n.toFixed(2);
  }

  function fmtAgeHuman(ageMonths, lang) {
    const totalM = Math.round(ageMonths);
    const years = Math.floor(totalM / 12);
    const months = totalM % 12;
    if (lang === "TR") {
      return years === 0 ? `${ageMonths.toFixed(1)} ay` : `${years} yıl ${months} ay (${ageMonths.toFixed(1)} ay)`;
    }
    if (lang === "FI") {
      return years === 0 ? `${ageMonths.toFixed(1)} kk` : `${years} v ${months} kk (${ageMonths.toFixed(1)} kk)`;
    }
    return years === 0 ? `${ageMonths.toFixed(1)} mo` : `${years}y ${months}m (${ageMonths.toFixed(1)} mo)`;
  }

  function renderZChart(items) {
    const container = $("pedChart");
    if (!items || items.length === 0) {
      container.classList.add("hidden");
      container.innerHTML = "";
      return;
    }
    container.classList.remove("hidden");
    let html = `<div class="zchart-axis"><span>-4 SD</span><span>-2</span><span>0</span><span>+2</span><span>+4 SD</span></div>`;
    for (const item of items) {
      const clamped = Math.max(-4, Math.min(4, item.zscore));
      const pct = ((clamped + 4) / 8) * 100;
      html += `
        <div class="zchart-row">
          <div class="zchart-label" title="${item.label}">${item.label}</div>
          <div class="zchart-track">
            <div class="zchart-center"></div>
            <div class="zchart-dot ${item.severity}" style="left:${pct.toFixed(1)}%"></div>
          </div>
          <div class="zchart-val">${fmtSigned(item.zscore)} SD</div>
        </div>`;
    }
    container.innerHTML = html;
  }

  function renderPediatric() {
    const res = state.lastPediatric;
    if (!res) {
      setBadge($("pedBadge"), null);
      renderZChart([]);
      $("pedReport").textContent = "";
      $("btnPedCopy").classList.add("hidden");
      state.lastPediatricAhbs = "";
      return;
    }
    const lang = state.lang;
    const sexLabel = tr(lang, res.sex === "M" ? "ped_sex_m" : "ped_sex_f");
    const stdLabel = tr(lang, res.standard_key === "who_2006" ? "ped_rep_std_2006" : "ped_rep_std_2007");
    const refBadgeKey = {
      routine: "ped_ref_routine",
      close_followup: "ped_ref_close",
      refer: "ped_ref_refer",
    }[res.referral_level];
    const badge = tr(lang, refBadgeKey);

    const indicators = [
      res.height_for_age,
      res.weight_for_age,
      res.bmi_for_age,
      res.weight_for_lenhei,
      res.head_circ_for_age,
    ].filter(Boolean);

    const chartItems = [];
    const anthroLines = [];
    for (const ind of indicators) {
      const indLabel = tr(lang, `ped_ind_${ind.indicator_key}`);
      const statLabel = tr(lang, ind.status_key);
      const pStr = fmtPercentile(ind.percentile);
      const valStr = `${ind.value} ${ind.unit}`;
      const flagMark = ind.flagged_implausible ? " [!]" : "";
      anthroLines.push(`• ${indLabel}: ${valStr}  →  ${fmtSigned(ind.zscore)} SDS (${pStr}.p) — ${statLabel}${flagMark}`);
      chartItems.push({ label: indLabel, zscore: ind.zscore, severity: ind.severity });
    }

    const sections = [];
    const ageStr = fmtAgeHuman(res.chronological_age_months, lang);
    const headerLines = [`${tr(lang, "ped_rep_patient")}: ${sexLabel} | ${tr(lang, "ped_rep_age")}: ${ageStr}`];
    if (res.corrected_for_prematurity && res.gestational_weeks !== null) {
      headerLines.push(
        `  ↳ ${tr(lang, "ped_rep_corrected_age", { ga: res.gestational_weeks })}: ${fmtAgeHuman(res.effective_age_months, lang)}`
      );
    }
    if (Math.abs(res.height_adjustment_cm) > 1e-6) {
      headerLines.push(
        `  ↳ ${tr(lang, "ped_rep_height_adj", { adj: res.height_adjustment_cm, std: res.standardized_height_cm })}`
      );
    }
    sections.push(headerLines.join("\n"));

    let anthroBlock = `${tr(lang, "ped_rep_anthro")}:\n` + anthroLines.join("\n");
    if (!res.weight_for_age) {
      anthroBlock += `\n  (${tr(lang, "ped_rep_waz_note_10y")})`;
    }
    sections.push(anthroBlock);

    if (res.target_height) {
      const th = res.target_height;
      const interpKey =
        th.delta_from_target_sds < -1.5
          ? "ped_rep_target_below"
          : th.delta_from_target_sds > 1.5
          ? "ped_rep_target_above"
          : "ped_rep_target_aligned";
      sections.push(
        `${tr(lang, "ped_rep_target_title")}:\n` +
          `• ${tr(lang, "ped_rep_target_line", {
            target: th.target_cm,
            rmin: th.range_min_cm,
            rmax: th.range_max_cm,
            tsds: th.target_sds,
            delta: th.delta_from_target_sds,
          })}\n` +
          `• ${tr(lang, interpKey)}`
      );
    }

    if (res.growth_velocity) {
      const gv = res.growth_velocity;
      const velLines = [
        `${tr(lang, "ped_rep_vel_title")}:`,
        "• " +
          tr(lang, "ped_rep_vel_line", {
            months: gv.interval_months,
            vel: gv.cm_per_year,
            prev_sds: gv.prev_height_zscore || 0,
            curr_sds: res.height_for_age.zscore,
            delta: gv.delta_height_sds || 0,
          }),
      ];
      if (gv.min_expected_cm_per_year !== null) {
        velLines.push(`• ${tr(lang, "ped_rep_vel_expected", { min_v: gv.min_expected_cm_per_year })}`);
      }
      if (gv.short_interval_warning) {
        velLines.push(`• ${tr(lang, "ped_rep_vel_short_warn")}`);
      }
      sections.push(velLines.join("\n"));
    }

    const refLines = [`${tr(lang, "ped_rep_ref_title")}: ${badge}`];
    if (res.referral_level === "routine") {
      refLines.push(`• ${tr(lang, "ped_ref_routine_note")}`);
    } else if (res.referral_level === "close_followup") {
      refLines.push(`• ${tr(lang, "ped_ref_close_note")}`);
      for (const fk of res.flag_keys) refLines.push(`  - ${tr(lang, fk)}`);
    } else {
      refLines.push(`• ${tr(lang, "ped_ref_refer_note")}`);
      for (const fk of res.flag_keys) refLines.push(`  - ${tr(lang, fk)}`);
    }
    sections.push(refLines.join("\n"));
    sections.push(tr(lang, "ped_rep_source_footer", { standard: stdLabel }));

    // AHBS compact summary
    const haz = res.height_for_age;
    const baz = res.bmi_for_age;
    const ahbs = [
      `${sexLabel}, ${ageStr}`,
      `${tr(lang, "field_height")}: ${haz.value} cm (${fmtSigned(haz.zscore)} SDS, ${fmtPercentile(haz.percentile)}.p)`,
    ];
    if (res.weight_for_age) {
      const waz = res.weight_for_age;
      ahbs.push(`${tr(lang, "field_weight")}: ${waz.value} kg (${fmtSigned(waz.zscore)} SDS, ${fmtPercentile(waz.percentile)}.p)`);
    } else {
      ahbs.push(`${tr(lang, "field_weight")}: ${res.weight_kg} kg`);
    }
    ahbs.push(`${tr(lang, "res_bmi")}: ${baz.value} (${fmtSigned(baz.zscore)} SDS, ${fmtPercentile(baz.percentile)}.p)`);
    if (res.head_circ_for_age) {
      const hcz = res.head_circ_for_age;
      ahbs.push(`${tr(lang, "field_head_circ")}: ${hcz.value} cm (${fmtSigned(hcz.zscore)} SDS, ${fmtPercentile(hcz.percentile)}.p)`);
    }
    if (res.target_height) {
      const th = res.target_height;
      ahbs.push(
        lang === "TR"
          ? `Hedef Boy: ${th.target_cm} cm (${fmtSigned(th.target_sds)} SDS, Δ${fmtSigned(th.delta_from_target_sds)})`
          : `Target Ht: ${th.target_cm} cm (${fmtSigned(th.target_sds)} SDS, Δ${fmtSigned(th.delta_from_target_sds)})`
      );
    }
    if (res.growth_velocity) {
      ahbs.push(
        lang === "TR"
          ? `Hız: ${res.growth_velocity.cm_per_year.toFixed(1)} cm/yıl`
          : `Vel: ${res.growth_velocity.cm_per_year.toFixed(1)} cm/yr`
      );
    }
    ahbs.push(`[${badge} | ${stdLabel}]`);
    state.lastPediatricAhbs = ahbs.join(" | ");

    setBadge($("pedBadge"), badge, res.referral_severity);
    renderZChart(chartItems);
    $("pedReport").textContent = sections.join("\n\n");
    $("btnPedCopy").classList.remove("hidden");
  }

  function renderBmi() {
    const r = state.lastBmi;
    if (!r) {
      setBadge($("bmiBadge"), null);
      $("bmiReport").textContent = "";
      return;
    }
    const lang = state.lang;
    const cat = tr(lang, r.category_key);
    const interp = tr(lang, r.interpretation_key);
    setBadge($("bmiBadge"), `${r.bmi} • ${cat}`, r.severity);
    $("bmiReport").textContent =
      `${tr(lang, "res_bmi")}: ${r.bmi}\n` +
      `${tr(lang, "res_category")}: ${cat}\n` +
      `${tr(lang, "res_healthy_range")}: ${r.healthy_weight_min} – ${r.healthy_weight_max} kg\n\n` +
      `${tr(lang, "res_interpretation")}:\n${interp}`;
  }

  function renderSleep() {
    const r = state.lastSleep;
    if (!r) {
      setBadge($("sleepBadge"), null);
      $("sleepReport").textContent = "";
      return;
    }
    const lang = state.lang;
    const cat = tr(lang, r.category_key);
    const tips = r.tip_keys.map((k) => `• ${tr(lang, k)}`).join("\n");
    setBadge($("sleepBadge"), `${r.hours}h • ${cat}`, r.severity);
    $("sleepReport").textContent =
      `${tr(lang, "res_category")}: ${cat}\n\n` +
      `${tr(lang, "res_summary")}:\n${tr(lang, r.message_key)}\n\n` +
      `${tr(lang, "res_tips")}:\n${tips}`;
  }

  function renderWater() {
    const r = state.lastWater;
    if (!r) {
      setBadge($("waterBadge"), null);
      $("waterReport").textContent = "";
      return;
    }
    const lang = state.lang;
    const tips = r.tip_keys.map((k) => `• ${tr(lang, k)}`).join("\n");
    setBadge($("waterBadge"), `${r.liters} L • ${tr(lang, "res_water_badge")}`, r.severity);
    $("waterReport").textContent =
      `${tr(lang, "field_weight")}: ${r.weight_kg.toFixed(1)} kg\n` +
      `${tr(lang, "res_water_need")}: ${r.liters} L\n\n` +
      `${tr(lang, "res_summary")}:\n${tr(lang, "water_msg_template", { liters: r.liters })}\n\n` +
      `${tr(lang, "res_tips")}:\n${tips}`;
  }

  function updateLanguageUI() {
    const lang = state.lang;
    document.documentElement.lang = lang.toLowerCase();
    document.title = tr(lang, "win_title");
    $("langSelect").value = lang;
    $("consentLangSelect").value = lang;

    $("hdrTitle").textContent = tr(lang, "header");
    $("hdrSub").textContent = tr(lang, "sub");
    $("btnSources").textContent = tr(lang, "btn_sources");
    $("legalBanner").textContent = tr(lang, "legal_banner");
    $("footerTip").textContent = tr(lang, "footer");

    $("tabBtnPediatric").textContent = tr(lang, "tab_pediatric");
    $("tabBtnBmi").textContent = tr(lang, "tab_bmi");
    $("tabBtnSleep").textContent = tr(lang, "tab_sleep");
    $("tabBtnWater").textContent = tr(lang, "tab_water");

    // Pediatric labels
    $("pedSecBasic").textContent = tr(lang, "ped_sec_basic");
    $("pedSecOptional").textContent = tr(lang, "ped_sec_optional");
    $("pedLblSex").textContent = tr(lang, "ped_lbl_sex");
    $("pedSexM").textContent = tr(lang, "ped_sex_m");
    $("pedSexF").textContent = tr(lang, "ped_sex_f");
    $("pedLblAgeMode").textContent = tr(lang, "ped_lbl_age_mode");
    $("pedModeYm").textContent = tr(lang, "ped_mode_ym");
    $("pedModeDob").textContent = tr(lang, "ped_mode_dob");
    $("pedLblYears").textContent = tr(lang, "ped_lbl_years");
    $("pedLblMonths").textContent = tr(lang, "ped_lbl_months");
    $("pedLblDob").textContent = tr(lang, "ped_lbl_dob");
    $("pedLblHeight").textContent = tr(lang, "ped_lbl_height");
    $("pedLblWeight").textContent = tr(lang, "ped_lbl_weight");
    $("pedLblPos").textContent = tr(lang, "ped_lbl_pos");
    $("pedPosAuto").textContent = tr(lang, "ped_pos_auto");
    $("pedPosLying").textContent = tr(lang, "ped_pos_lying");
    $("pedPosStanding").textContent = tr(lang, "ped_pos_standing");
    $("pedLblHc").textContent = tr(lang, "ped_lbl_hc");
    $("pedLblGa").textContent = tr(lang, "ped_lbl_ga");
    $("pedLblMother").textContent = tr(lang, "ped_lbl_mother");
    $("pedLblFather").textContent = tr(lang, "ped_lbl_father");
    $("pedLblPrevH").textContent = tr(lang, "ped_lbl_prev_h");
    $("pedLblPrevM").textContent = tr(lang, "ped_lbl_prev_m");
    $("btnPedCalc").textContent = tr(lang, "btn_calc");
    $("btnPedClear").textContent = tr(lang, "btn_clear");
    $("btnPedCopy").textContent = tr(lang, "btn_copy_ahbs");
    $("pedResultTitle").textContent = tr(lang, "lbl_result");

    // BMI / Sleep / Water
    $("bmiInputsTitle").textContent = tr(lang, "lbl_inputs");
    $("bmiResultTitle").textContent = tr(lang, "lbl_result");
    $("lblBmiHeight").textContent = tr(lang, "lbl_height");
    $("lblBmiWeight").textContent = tr(lang, "lbl_weight");
    $("btnBmiCalc").textContent = tr(lang, "btn_calc");
    $("btnBmiClear").textContent = tr(lang, "btn_clear");

    $("sleepInputsTitle").textContent = tr(lang, "lbl_inputs");
    $("sleepResultTitle").textContent = tr(lang, "lbl_result");
    $("lblSleepHours").textContent = tr(lang, "lbl_sleep_hours");
    $("btnSleepCalc").textContent = tr(lang, "btn_analyze");
    $("btnSleepClear").textContent = tr(lang, "btn_clear");

    $("waterInputsTitle").textContent = tr(lang, "lbl_inputs");
    $("waterResultTitle").textContent = tr(lang, "lbl_result");
    $("lblWaterWeight").textContent = tr(lang, "lbl_weight");
    $("btnWaterCalc").textContent = tr(lang, "btn_estimate");
    $("btnWaterClear").textContent = tr(lang, "btn_clear");

    // Consent & Provenance modals
    $("consentTitle").textContent = tr(lang, "consent_title");
    $("consentBanner").textContent = tr(lang, "consent_banner");
    $("consentBody").textContent = tr(lang, "consent_body");
    $("consentCheckLabel").textContent = tr(lang, "consent_checkbox");
    $("btnConsentAccept").textContent = tr(lang, "consent_accept");
    $("btnConsentDecline").textContent = tr(lang, "consent_decline");

    $("provTitle").textContent = tr(lang, "prov_title");
    if (state.datasets) {
      const sha05 = state.datasets.who05.metadata.commit_sha.slice(0, 10);
      const sha519 = state.datasets.who519.metadata.commit_sha.slice(0, 10);
      $("provBody").textContent = tr(lang, "prov_body", { sha_0_5: sha05, sha_5_19: sha519 });
    }

    renderPediatric();
    renderBmi();
    renderSleep();
    renderWater();
  }

  function wireEvents() {
    // Tabs
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
        document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
        btn.classList.add("active");
        $(`tab-${btn.dataset.tab}`).classList.add("active");
      });
    });

    // Language switchers
    const onLangChange = (val) => {
      state.lang = val;
      localStorage.setItem(LANG_KEY, val);
      updateLanguageUI();
    };
    $("langSelect").addEventListener("change", (e) => onLangChange(e.target.value));
    $("consentLangSelect").addEventListener("change", (e) => onLangChange(e.target.value));

    // Age mode toggle
    document.querySelectorAll('input[name="pedAgeMode"]').forEach((r) => {
      r.addEventListener("change", () => {
        const isDob = document.querySelector('input[name="pedAgeMode"]:checked').value === "dob";
        $("pedWrapYears").classList.toggle("hidden", isDob);
        $("pedWrapMonths").classList.toggle("hidden", isDob);
        $("pedWrapDob").classList.toggle("hidden", !isDob);
      });
    });

    // Pediatric Calculate
    $("btnPedCalc").addEventListener("click", () => {
      showError("pedError", null);
      try {
        const sex = document.querySelector('input[name="pedSex"]:checked').value;
        const ageMode = document.querySelector('input[name="pedAgeMode"]:checked').value;
        let ageMonths = null;
        let birthDate = null;

        if (ageMode === "dob") {
          const dobRaw = $("pedDob").value;
          if (!dobRaw) {
            throw new HMIEngine.ValidationError("err_ped_age_required", "");
          }
          const [y, m, d] = dobRaw.split("-").map(Number);
          birthDate = new Date(y, m - 1, d);
        } else {
          const yrs = parseOptionalFloat($("pedYears").value, "field_years");
          const mos = parseOptionalFloat($("pedMonths").value, "field_months");
          if (yrs === null && mos === null) {
            throw new HMIEngine.ValidationError("err_ped_age_required", "");
          }
          ageMonths = (yrs || 0) * 12 + (mos || 0);
        }

        const heightCm = parseFloatFlexible($("pedHeight").value, "field_height");
        const weightKg = parseFloatFlexible($("pedWeight").value, "field_weight");
        const measurePosition = $("pedPos").value;
        const headCircCm = parseOptionalFloat($("pedHc").value, "field_head_circ");
        const gestationalWeeks = parseOptionalFloat($("pedGa").value, "field_ga");
        const motherHeightCm = parseOptionalFloat($("pedMother").value, "field_mother_height");
        const fatherHeightCm = parseOptionalFloat($("pedFather").value, "field_father_height");
        const prevHeightCm = parseOptionalFloat($("pedPrevH").value, "field_prev_height");
        const prevMonthsAgo = parseOptionalFloat($("pedPrevM").value, "field_prev_months");

        state.lastPediatric = HMIEngine.analyzePediatricGrowth(state.datasets, {
          sex,
          heightCm,
          weightKg,
          ageMonths,
          birthDate,
          measurePosition,
          headCircCm,
          gestationalWeeks,
          motherHeightCm,
          fatherHeightCm,
          prevHeightCm,
          prevMonthsAgo,
        });
        renderPediatric();
      } catch (err) {
        showError("pedError", formatError(err));
      }
    });

    $("btnPedClear").addEventListener("click", () => {
      ["pedYears", "pedMonths", "pedDob", "pedHeight", "pedWeight", "pedHc", "pedGa", "pedMother", "pedFather", "pedPrevH", "pedPrevM"].forEach(
        (id) => ($(id).value = "")
      );
      $("pedPos").value = "auto";
      showError("pedError", null);
      state.lastPediatric = null;
      renderPediatric();
    });

    $("btnPedCopy").addEventListener("click", async () => {
      if (!state.lastPediatricAhbs) return;
      try {
        await navigator.clipboard.writeText(state.lastPediatricAhbs);
        $("btnPedCopy").textContent = tr(state.lang, "btn_copied");
        setTimeout(() => {
          $("btnPedCopy").textContent = tr(state.lang, "btn_copy_ahbs");
        }, 1800);
      } catch {
        window.prompt("AHBS:", state.lastPediatricAhbs);
      }
    });

    // BMI
    $("btnBmiCalc").addEventListener("click", () => {
      showError("bmiError", null);
      try {
        const h = parseFloatFlexible($("bmiHeight").value, "field_height");
        const w = parseFloatFlexible($("bmiWeight").value, "field_weight");
        state.lastBmi = HMIEngine.analyzeBmi(w, h);
        renderBmi();
      } catch (err) {
        showError("bmiError", formatError(err));
      }
    });
    $("btnBmiClear").addEventListener("click", () => {
      $("bmiHeight").value = "";
      $("bmiWeight").value = "";
      showError("bmiError", null);
      state.lastBmi = null;
      renderBmi();
    });

    // Sleep
    $("btnSleepCalc").addEventListener("click", () => {
      showError("sleepError", null);
      try {
        const h = parseFloatFlexible($("sleepHours").value, "field_sleep");
        state.lastSleep = HMIEngine.analyzeSleep(h);
        renderSleep();
      } catch (err) {
        showError("sleepError", formatError(err));
      }
    });
    $("btnSleepClear").addEventListener("click", () => {
      $("sleepHours").value = "";
      showError("sleepError", null);
      state.lastSleep = null;
      renderSleep();
    });

    // Water
    $("btnWaterCalc").addEventListener("click", () => {
      showError("waterError", null);
      try {
        const w = parseFloatFlexible($("waterWeight").value, "field_weight");
        state.lastWater = HMIEngine.analyzeWater(w);
        renderWater();
      } catch (err) {
        showError("waterError", formatError(err));
      }
    });
    $("btnWaterClear").addEventListener("click", () => {
      $("waterWeight").value = "";
      showError("waterError", null);
      state.lastWater = null;
      renderWater();
    });

    // Enter key submit inside each tab
    $("tab-pediatric").addEventListener("keydown", (e) => {
      if (e.key === "Enter" && e.target.tagName === "INPUT") $("btnPedCalc").click();
    });
    $("tab-bmi").addEventListener("keydown", (e) => {
      if (e.key === "Enter" && e.target.tagName === "INPUT") $("btnBmiCalc").click();
    });
    $("tab-sleep").addEventListener("keydown", (e) => {
      if (e.key === "Enter" && e.target.tagName === "INPUT") $("btnSleepCalc").click();
    });
    $("tab-water").addEventListener("keydown", (e) => {
      if (e.key === "Enter" && e.target.tagName === "INPUT") $("btnWaterCalc").click();
    });

    // Provenance modal
    $("btnSources").addEventListener("click", () => $("provModal").classList.remove("hidden"));
    $("btnProvClose").addEventListener("click", () => $("provModal").classList.add("hidden"));
    $("provModal").addEventListener("click", (e) => {
      if (e.target === $("provModal")) $("provModal").classList.add("hidden");
    });

    // Consent modal
    $("consentCheck").addEventListener("change", (e) => {
      $("btnConsentAccept").disabled = !e.target.checked;
    });
    $("btnConsentAccept").addEventListener("click", () => {
      if (!$("consentCheck").checked) return;
      localStorage.setItem(CONSENT_KEY, CONSENT_VERSION);
      $("consentModal").classList.add("hidden");
    });
    $("btnConsentDecline").addEventListener("click", () => {
      document.body.innerHTML =
        `<div style="max-width:560px;margin:60px auto;padding:24px;font-family:Segoe UI,sans-serif;text-align:center;">` +
        `<h2>${tr(state.lang, "consent_title")}</h2>` +
        `<p>${tr(state.lang, "consent_banner")}</p>` +
        `<button class="btn-primary" onclick="location.reload()">↻</button>` +
        `</div>`;
    });
  }

  async function init() {
    try {
      const [i18n, who05, who519] = await Promise.all([
        fetch("data/i18n.json").then((r) => r.json()),
        fetch("data/who_0_5.json").then((r) => r.json()),
        fetch("data/who_5_19.json").then((r) => r.json()),
      ]);
      state.i18n = i18n;
      state.datasets = { who05, who519 };
      wireEvents();
      updateLanguageUI();

      if (localStorage.getItem(CONSENT_KEY) !== CONSENT_VERSION) {
        $("consentModal").classList.remove("hidden");
      }
    } catch (err) {
      document.body.innerHTML = `<pre style="padding:20px;color:#991b1b;">Failed to load WHO offline data: ${err}</pre>`;
    }
  }

  init();
})();
