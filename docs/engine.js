/* Health Micro-Insights — WHO 0-19y Pediatric Growth & Clinical Engine (JS)
 * Exact 1:1 port of source/core/pediatric_growth.py, bmi.py, sleep.py, water.py
 * Copyright (c) 2026 Mehmet Said Gözel (@medtoai). All Rights Reserved.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.HMIEngine = factory();
  }
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  const DAYS_PER_MONTH = 30.4375;
  const MAX_AGE_MONTHS = 228.0;
  const MAX_DAYS_0_5 = 1826;
  const RECUMBENT_CUTOFF_DAYS = 731;

  class ValidationError extends Error {
    constructor(code, message, params = {}) {
      super(message);
      this.name = "ValidationError";
      this.code = code;
      this.params = params;
    }
  }

  function roundN(val, digits) {
    const f = Math.pow(10, digits);
    return Math.round((val + Number.EPSILON) * f) / f;
  }

  // Abramowitz & Stegun 7.1.26 erf approximation (max error < 1.5e-7)
  function erf(x) {
    const sign = x >= 0 ? 1 : -1;
    const ax = Math.abs(x);
    const t = 1.0 / (1.0 + 0.3275911 * ax);
    const y =
      1.0 -
      (((((1.061405429 * t - 1.453152027) * t + 1.421413741) * t - 0.284496736) * t +
        0.254829592) *
        t) *
        Math.exp(-ax * ax);
    return sign * y;
  }

  function computeZscoreUnadjusted(y, l, m, s) {
    if (Math.abs(l) < 1e-9) {
      return Math.log(y / m) / s;
    }
    return (Math.pow(y / m, l) - 1.0) / (l * s);
  }

  function computeZscoreAdjusted(y, l, m, s) {
    const z = computeZscoreUnadjusted(y, l, m, s);
    if (Math.abs(z) <= 3.0) return z;

    const calcSd = (sd) => {
      if (Math.abs(l) < 1e-9) return m * Math.exp(s * sd);
      return m * Math.pow(1.0 + l * s * sd, 1.0 / l);
    };

    if (z > 3.0) {
      const sd3pos = calcSd(3.0);
      const sd23pos = sd3pos - calcSd(2.0);
      return 3.0 + (y - sd3pos) / sd23pos;
    }
    const sd3neg = calcSd(-3.0);
    const sd23neg = calcSd(-2.0) - sd3neg;
    return -3.0 + (y - sd3neg) / sd23neg;
  }

  function zscoreToPercentile(z) {
    return 0.5 * (1.0 + erf(z / Math.SQRT2)) * 100.0;
  }

  function sexCode(sex) {
    const norm = String(sex || "").trim().toUpperCase();
    if (["M", "E", "1", "MALE", "ERKEK"].includes(norm)) return "1";
    if (["F", "K", "2", "FEMALE", "KIZ", "KADIN"].includes(norm)) return "2";
    throw new ValidationError("err_ped_sex", "Sex must be male (M) or female (F).");
  }

  function lookupAge05(who05, tableName, sCode, ageDays) {
    const table = who05[tableName][sCode];
    const clamped = Math.max(0, Math.min(MAX_DAYS_0_5, Math.trunc(ageDays)));
    return table[String(clamped)];
  }

  function lookupAge519(who519, tableName, sCode, ageMonths) {
    const table = who519[tableName][sCode];
    const low = Math.floor(ageMonths);
    const frac = ageMonths - low;
    const [l0, m0, s0] = table[String(low)];
    if (frac <= 1e-9 || !table[String(low + 1)]) {
      return [l0, m0, s0];
    }
    const [l1, m1, s1] = table[String(low + 1)];
    return [l0 + frac * (l1 - l0), m0 + frac * (m1 - m0), s0 + frac * (s1 - s0)];
  }

  function lookupLenhei05(who05, tableName, sCode, lenheiCm) {
    const table = who05[tableName][sCode];
    const [minVal, maxVal] = tableName === "wfl" ? [45.0, 110.0] : [65.0, 120.0];
    if (lenheiCm < minVal || lenheiCm > maxVal) return null;

    const lowTenths = Math.floor(lenheiCm * 10.0 + 1e-9);
    const lowVal = lowTenths / 10.0;
    const diff = (lenheiCm - lowVal) / 0.1;
    const lowKey = lowVal.toFixed(1);
    if (!table[lowKey]) return null;
    const [l0, m0, s0] = table[lowKey];
    if (diff <= 1e-9) return [l0, m0, s0];

    const uppKey = ((lowTenths + 1) / 10.0).toFixed(1);
    if (!table[uppKey]) return [l0, m0, s0];
    const [l1, m1, s1] = table[uppKey];
    return [l0 + diff * (l1 - l0), m0 + diff * (m1 - m0), s0 + diff * (s1 - s0)];
  }

  function classifyHaz(z) {
    if (z < -3.0) return ["ped_stat_haz_severe_short", "danger"];
    if (z < -2.0) return ["ped_stat_haz_short", "danger"];
    if (z <= 2.0) return ["ped_stat_normal", "success"];
    if (z <= 2.5) return ["ped_stat_haz_tall", "info"];
    return ["ped_stat_haz_very_tall", "warning"];
  }

  function classifyWaz(z) {
    if (z < -3.0) return ["ped_stat_waz_severe_low", "danger"];
    if (z < -2.0) return ["ped_stat_waz_low", "warning"];
    if (z <= 2.0) return ["ped_stat_normal", "success"];
    return ["ped_stat_waz_high", "warning"];
  }

  function classifyBazOrWhz(z, underFive) {
    if (z < -3.0) return ["ped_stat_baz_severe_thin", "danger"];
    if (z < -2.0) return ["ped_stat_baz_thin", "warning"];
    if (z <= 1.0) return ["ped_stat_normal", "success"];
    if (underFive) {
      if (z <= 2.0) return ["ped_stat_baz_risk_overweight", "info"];
      if (z <= 3.0) return ["ped_stat_baz_overweight", "warning"];
      return ["ped_stat_baz_obese", "danger"];
    }
    if (z <= 2.0) return ["ped_stat_baz_overweight", "warning"];
    return ["ped_stat_baz_obese", "danger"];
  }

  function classifyHcz(z) {
    if (z < -3.0) return ["ped_stat_hcz_severe_micro", "danger"];
    if (z < -2.0) return ["ped_stat_hcz_micro", "danger"];
    if (z <= 2.0) return ["ped_stat_normal", "success"];
    if (z <= 3.0) return ["ped_stat_hcz_macro", "danger"];
    return ["ped_stat_hcz_severe_macro", "danger"];
  }

  function computeHeightZscoreAtAge(who05, who519, sCode, ageMonths, ageDays, heightCm) {
    if (ageMonths < 60.0) {
      const [l, m, s] = lookupAge05(who05, "lhfa", sCode, ageDays);
      return [roundN(computeZscoreUnadjusted(heightCm, l, m, s), 2), "who_2006"];
    }
    const [l, m, s] = lookupAge519(who519, "hfa", sCode, ageMonths);
    return [roundN(computeZscoreUnadjusted(heightCm, l, m, s), 2), "who_2007"];
  }

  function minExpectedHeightVelocity(ageMonths) {
    if (ageMonths < 12.0) return 18.0;
    if (ageMonths < 24.0) return 8.0;
    if (ageMonths < 48.0) return 5.5;
    if (ageMonths < 144.0) return 4.5;
    return null;
  }

  function standardizeHeight(heightCm, ageDays, measurePosition) {
    const pos = String(measurePosition || "auto").trim().toLowerCase();
    if (pos === "auto" || ageDays > MAX_DAYS_0_5) return [heightCm, 0.0];
    if (ageDays < RECUMBENT_CUTOFF_DAYS && (pos === "standing" || pos === "h")) {
      return [roundN(heightCm + 0.7, 2), 0.7];
    }
    if (ageDays >= RECUMBENT_CUTOFF_DAYS && (pos === "lying" || pos === "l")) {
      return [roundN(heightCm - 0.7, 2), -0.7];
    }
    return [heightCm, 0.0];
  }

  function analyzePediatricGrowth(datasets, params) {
    const { who05, who519 } = datasets;
    const {
      sex,
      heightCm,
      weightKg,
      ageMonths = null,
      ageDays = null,
      birthDate = null,
      examDate = null,
      measurePosition = "auto",
      headCircCm = null,
      gestationalWeeks = null,
      motherHeightCm = null,
      fatherHeightCm = null,
      prevHeightCm = null,
      prevMonthsAgo = null,
    } = params;

    const sCode = sexCode(sex);
    const sexNorm = sCode === "1" ? "M" : "F";

    let chronDays, chronMonths;
    if (birthDate instanceof Date) {
      const ref = examDate instanceof Date ? examDate : new Date();
      const utcBirth = Date.UTC(birthDate.getFullYear(), birthDate.getMonth(), birthDate.getDate());
      const utcRef = Date.UTC(ref.getFullYear(), ref.getMonth(), ref.getDate());
      const deltaDays = Math.round((utcRef - utcBirth) / 86400000);
      if (deltaDays < 0) {
        throw new ValidationError("err_ped_birth_future", "Birth date cannot be after exam date.");
      }
      chronDays = deltaDays;
      chronMonths = chronDays / DAYS_PER_MONTH;
    } else if (ageDays !== null && ageDays !== undefined) {
      if (ageDays < 0) {
        throw new ValidationError("err_ped_age_range", "Age must be between 0 and 19 years.");
      }
      chronDays = Math.trunc(ageDays);
      chronMonths = chronDays / DAYS_PER_MONTH;
    } else if (ageMonths !== null && ageMonths !== undefined) {
      if (ageMonths < 0) {
        throw new ValidationError("err_ped_age_range", "Age must be between 0 and 19 years.");
      }
      chronMonths = Number(ageMonths);
      chronDays = Math.round(chronMonths * DAYS_PER_MONTH);
    } else {
      throw new ValidationError("err_ped_age_required", "Please enter birth date or age.");
    }

    if (chronMonths > MAX_AGE_MONTHS + 1e-6) {
      throw new ValidationError("err_ped_age_range", "Age must be between 0 and 19 years.");
    }

    if (!(heightCm >= 35.0 && heightCm <= 220.0)) {
      throw new ValidationError("err_ped_height_range", "Height must be 35-220 cm.", { min: 35, max: 220 });
    }
    if (!(weightKg >= 1.0 && weightKg <= 200.0)) {
      throw new ValidationError("err_ped_weight_range", "Weight must be 1-200 kg.", { min: 1, max: 200 });
    }
    if (headCircCm !== null && !(headCircCm >= 25.0 && headCircCm <= 65.0)) {
      throw new ValidationError("err_ped_hc_range", "Head circumference must be 25-65 cm.", { min: 25, max: 65 });
    }

    let corrected = false;
    let effDays = chronDays;
    let effMonths = chronMonths;
    if (gestationalWeeks !== null) {
      if (!(gestationalWeeks >= 22.0 && gestationalWeeks <= 42.0)) {
        throw new ValidationError("err_ped_ga_range", "GA must be 22-42 weeks.", { min: 22, max: 42 });
      }
      if (gestationalWeeks < 37.0 && chronDays < RECUMBENT_CUTOFF_DAYS) {
        const corrDays = Math.round((40.0 - gestationalWeeks) * 7.0);
        effDays = Math.max(0, chronDays - corrDays);
        effMonths = effDays / DAYS_PER_MONTH;
        corrected = true;
      }
    }

    const [stdHeightCm, heightAdj] = standardizeHeight(heightCm, effDays, measurePosition);
    const bmiVal = weightKg / Math.pow(stdHeightCm / 100.0, 2);
    const underFive = effMonths < 60.0 && effDays <= MAX_DAYS_0_5;
    const standardKey = underFive ? "who_2006" : "who_2007";

    // 1. HAZ
    const [haz, hazStd] = computeHeightZscoreAtAge(who05, who519, sCode, effMonths, effDays, stdHeightCm);
    const [hazStatus, hazSev] = classifyHaz(haz);
    const hazRes = {
      indicator_key: "haz",
      value: roundN(stdHeightCm, 1),
      unit: "cm",
      zscore: haz,
      percentile: roundN(zscoreToPercentile(haz), 1),
      status_key: hazStatus,
      severity: hazSev,
      flagged_implausible: Math.abs(haz) > 6.0,
      source_standard_key: hazStd,
    };

    // 2. WAZ (0-10y)
    let wazRes = null;
    if (underFive) {
      const [lw, mw, sw] = lookupAge05(who05, "wfa", sCode, effDays);
      const waz = roundN(computeZscoreAdjusted(weightKg, lw, mw, sw), 2);
      const [wStat, wSev] = classifyWaz(waz);
      wazRes = {
        indicator_key: "waz",
        value: roundN(weightKg, 2),
        unit: "kg",
        zscore: waz,
        percentile: roundN(zscoreToPercentile(waz), 1),
        status_key: wStat,
        severity: wSev,
        flagged_implausible: waz < -6.0 || waz > 5.0,
        source_standard_key: "who_2006",
      };
    } else if (effMonths <= 120.0 + 1e-6) {
      const [lw, mw, sw] = lookupAge519(who519, "wfa", sCode, effMonths);
      const waz = roundN(computeZscoreAdjusted(weightKg, lw, mw, sw), 2);
      const [wStat, wSev] = classifyWaz(waz);
      wazRes = {
        indicator_key: "waz",
        value: roundN(weightKg, 2),
        unit: "kg",
        zscore: waz,
        percentile: roundN(zscoreToPercentile(waz), 1),
        status_key: wStat,
        severity: wSev,
        flagged_implausible: waz < -6.0 || waz > 5.0,
        source_standard_key: "who_2007",
      };
    }

    // 3. BAZ (0-19y)
    const [lb, mb, sb] = underFive
      ? lookupAge05(who05, "bfa", sCode, effDays)
      : lookupAge519(who519, "bfa", sCode, effMonths);
    const baz = roundN(computeZscoreAdjusted(bmiVal, lb, mb, sb), 2);
    const [bStat, bSev] = classifyBazOrWhz(baz, underFive);
    const bazRes = {
      indicator_key: "baz",
      value: roundN(bmiVal, 2),
      unit: "kg/m²",
      zscore: baz,
      percentile: roundN(zscoreToPercentile(baz), 1),
      status_key: bStat,
      severity: bSev,
      flagged_implausible: Math.abs(baz) > 5.0,
      source_standard_key: standardKey,
    };

    // 4. WHZ / WFL (0-5y)
    let whzRes = null;
    if (underFive) {
      const tbl = effDays < RECUMBENT_CUTOFF_DAYS ? "wfl" : "wfh";
      const lmsWh = lookupLenhei05(who05, tbl, sCode, stdHeightCm);
      if (lmsWh) {
        const [lwh, mwh, swh] = lmsWh;
        const whz = roundN(computeZscoreAdjusted(weightKg, lwh, mwh, swh), 2);
        const [whStat, whSev] = classifyBazOrWhz(whz, true);
        whzRes = {
          indicator_key: "whz",
          value: roundN(weightKg, 2),
          unit: "kg",
          zscore: whz,
          percentile: roundN(zscoreToPercentile(whz), 1),
          status_key: whStat,
          severity: whSev,
          flagged_implausible: Math.abs(whz) > 5.0,
          source_standard_key: "who_2006",
        };
      }
    }

    // 5. HCZ (0-5y)
    let hczRes = null;
    if (headCircCm !== null && underFive) {
      const [lhc, mhc, shc] = lookupAge05(who05, "hcfa", sCode, effDays);
      const hcz = roundN(computeZscoreUnadjusted(headCircCm, lhc, mhc, shc), 2);
      const [hcStat, hcSev] = classifyHcz(hcz);
      hczRes = {
        indicator_key: "hcz",
        value: roundN(headCircCm, 1),
        unit: "cm",
        zscore: hcz,
        percentile: roundN(zscoreToPercentile(hcz), 1),
        status_key: hcStat,
        severity: hcSev,
        flagged_implausible: Math.abs(hcz) > 5.0,
        source_standard_key: "who_2006",
      };
    }

    // 6. Genetic Target Height
    let targetRes = null;
    if (motherHeightCm !== null || fatherHeightCm !== null) {
      if (motherHeightCm === null || fatherHeightCm === null) {
        throw new ValidationError("err_ped_both_parents", "Enter both parents' heights.");
      }
      if (!(motherHeightCm >= 120.0 && motherHeightCm <= 220.0) || !(fatherHeightCm >= 120.0 && fatherHeightCm <= 220.0)) {
        throw new ValidationError("err_ped_parent_height", "Parental height 120-220 cm.", { min: 120, max: 220 });
      }
      const offset = sCode === "1" ? 13.0 : -13.0;
      const targetCm = (motherHeightCm + fatherHeightCm + offset) / 2.0;
      const [lt, mt, st] = lookupAge519(who519, "hfa", sCode, 228.0);
      const targetSds = roundN(computeZscoreUnadjusted(targetCm, lt, mt, st), 2);
      const deltaSds = roundN(haz - targetSds, 2);
      targetRes = {
        target_cm: roundN(targetCm, 1),
        range_min_cm: roundN(targetCm - 8.5, 1),
        range_max_cm: roundN(targetCm + 8.5, 1),
        target_sds: targetSds,
        delta_from_target_sds: deltaSds,
      };
    }

    // 7. Growth Velocity
    let velocityRes = null;
    if (prevHeightCm !== null || prevMonthsAgo !== null) {
      if (prevHeightCm === null || prevMonthsAgo === null) {
        throw new ValidationError("err_ped_both_prev", "Enter both previous height and months ago.");
      }
      if (!(prevHeightCm >= 35.0 && prevHeightCm <= 220.0)) {
        throw new ValidationError("err_ped_height_range", "Height must be 35-220 cm.", { min: 35, max: 220 });
      }
      if (prevMonthsAgo <= 0 || prevMonthsAgo > effMonths) {
        throw new ValidationError("err_ped_prev_interval", "Invalid interval.");
      }
      const intervalYears = prevMonthsAgo / 12.0;
      const cmPerYear = roundN((stdHeightCm - prevHeightCm) / intervalYears, 2);
      const prevAgeMonths = effMonths - prevMonthsAgo;
      const prevAgeDays = Math.max(0, Math.round(prevAgeMonths * DAYS_PER_MONTH));
      const [prevHaz] = computeHeightZscoreAtAge(who05, who519, sCode, prevAgeMonths, prevAgeDays, prevHeightCm);
      const deltaSds = roundN(haz - prevHaz, 2);
      const minVel = minExpectedHeightVelocity(effMonths);
      const shortInterval = prevMonthsAgo < 3.0;
      const belowExpected = minVel !== null && cmPerYear < minVel && !shortInterval;
      velocityRes = {
        interval_months: roundN(prevMonthsAgo, 1),
        cm_per_year: cmPerYear,
        prev_height_zscore: prevHaz,
        delta_height_sds: deltaSds,
        min_expected_cm_per_year: minVel,
        below_expected: belowExpected,
        short_interval_warning: shortInterval,
      };
    }

    // 8. Clinical Red-Flag & Referral Assessment
    const referFlags = [];
    const followupFlags = [];
    const indicators = [hazRes, wazRes, bazRes, whzRes, hczRes].filter(Boolean);
    if (indicators.some((i) => i.flagged_implausible)) {
      referFlags.push("flag_implausible_measurement");
    }
    if (haz < -2.0) referFlags.push("flag_short_stature");
    else if (haz < -1.5) followupFlags.push("flag_borderline_short");
    else if (haz > 2.5) referFlags.push("flag_extreme_tall");

    if (targetRes) {
      if (targetRes.delta_from_target_sds < -2.0) referFlags.push("flag_target_gap_severe");
      else if (targetRes.delta_from_target_sds < -1.5) followupFlags.push("flag_target_gap_moderate");
      else if (haz > 2.0 && targetRes.delta_from_target_sds > 1.5) referFlags.push("flag_extreme_tall");
    }

    if (velocityRes) {
      if (velocityRes.short_interval_warning) {
        followupFlags.push("flag_short_interval_velocity");
      } else {
        if (velocityRes.below_expected) referFlags.push("flag_low_velocity");
        if (velocityRes.delta_height_sds !== null && velocityRes.delta_height_sds <= -0.5) {
          referFlags.push("flag_height_sds_drop");
        }
      }
    }

    const isObese = (underFive && baz > 3.0) || (!underFive && baz > 2.0);
    const isOverweight = (underFive && baz > 2.0 && baz <= 3.0) || (!underFive && baz > 1.0 && baz <= 2.0);
    if (isObese && haz < -1.5) referFlags.push("flag_short_and_obese");
    else if (isObese) referFlags.push("flag_obesity");
    else if (isOverweight) followupFlags.push("flag_overweight");

    const severeUnder =
      baz < -3.0 || (wazRes && wazRes.zscore < -3.0) || (whzRes && whzRes.zscore < -3.0);
    const moderateUnder =
      baz < -2.0 || (wazRes && wazRes.zscore < -2.0) || (whzRes && whzRes.zscore < -2.0);
    if (severeUnder) referFlags.push("flag_severe_underweight");
    else if (moderateUnder) followupFlags.push("flag_moderate_underweight");

    if (hczRes && Math.abs(hczRes.zscore) > 2.0) referFlags.push("flag_head_circ_abnormal");

    const allFlags = [...new Set([...referFlags, ...followupFlags])];
    let referralLevel = "routine";
    let referralSeverity = "success";
    if (referFlags.length > 0) {
      referralLevel = "refer";
      referralSeverity = "danger";
    } else if (followupFlags.length > 0) {
      referralLevel = "close_followup";
      referralSeverity = "warning";
    }

    return {
      sex: sexNorm,
      chronological_age_months: roundN(chronMonths, 2),
      effective_age_months: roundN(effMonths, 2),
      effective_age_days: effDays,
      corrected_for_prematurity: corrected,
      gestational_weeks: gestationalWeeks,
      raw_height_cm: roundN(heightCm, 1),
      standardized_height_cm: roundN(stdHeightCm, 1),
      height_adjustment_cm: heightAdj,
      weight_kg: roundN(weightKg, 2),
      bmi: roundN(bmiVal, 2),
      head_circ_cm: headCircCm !== null ? roundN(headCircCm, 1) : null,
      standard_key: standardKey,
      height_for_age: hazRes,
      weight_for_age: wazRes,
      bmi_for_age: bazRes,
      weight_for_lenhei: whzRes,
      head_circ_for_age: hczRes,
      target_height: targetRes,
      growth_velocity: velocityRes,
      referral_level: referralLevel,
      referral_severity: referralSeverity,
      flag_keys: allFlags,
    };
  }

  function analyzeBmi(weightKg, heightCm) {
    if (!(weightKg >= 20.0 && weightKg <= 400.0)) {
      throw new ValidationError("err_bmi_weight_range", "Weight 20-400 kg.", { min: 20, max: 400 });
    }
    if (!(heightCm >= 100.0 && heightCm <= 250.0)) {
      throw new ValidationError("err_bmi_height_range", "Height 100-250 cm.", { min: 100, max: 250 });
    }
    const hm = heightCm / 100.0;
    const bmi = roundN(weightKg / (hm * hm), 2);
    let cat, interp, sev;
    if (bmi < 18.5) [cat, interp, sev] = ["cat_underweight", "interp_underweight", "warning"];
    else if (bmi < 25.0) [cat, interp, sev] = ["cat_normal", "interp_normal", "success"];
    else if (bmi < 30.0) [cat, interp, sev] = ["cat_overweight", "interp_overweight", "warning"];
    else if (bmi < 35.0) [cat, interp, sev] = ["cat_obese_1", "interp_obese_1", "danger"];
    else if (bmi < 40.0) [cat, interp, sev] = ["cat_obese_2", "interp_obese_2", "danger"];
    else [cat, interp, sev] = ["cat_obese_3", "interp_obese_3", "danger"];

    return {
      bmi,
      category_key: cat,
      interpretation_key: interp,
      severity: sev,
      healthy_weight_min: roundN(18.5 * hm * hm, 1),
      healthy_weight_max: roundN(24.9 * hm * hm, 1),
    };
  }

  function analyzeSleep(hours) {
    if (!(hours >= 0.0 && hours <= 24.0)) {
      throw new ValidationError("err_sleep_range", "Hours 0-24.", { min: 0, max: 24 });
    }
    if (hours < 5) {
      return {
        hours,
        category_key: "sleep_cat_very_low",
        message_key: "sleep_msg_very_low",
        tip_keys: ["sleep_tip_consistent_7days", "sleep_tip_caffeine", "sleep_tip_screens"],
        severity: "danger",
      };
    }
    if (hours < 7) {
      return {
        hours,
        category_key: "sleep_cat_low",
        message_key: "sleep_msg_low",
        tip_keys: ["sleep_tip_earlier", "sleep_tip_environment", "sleep_tip_meals"],
        severity: "warning",
      };
    }
    if (hours <= 9) {
      return {
        hours,
        category_key: "sleep_cat_recommended",
        message_key: "sleep_msg_recommended",
        tip_keys: ["sleep_tip_schedule", "sleep_tip_daylight", "sleep_tip_tired"],
        severity: "success",
      };
    }
    if (hours <= 11) {
      return {
        hours,
        category_key: "sleep_cat_high",
        message_key: "sleep_msg_high",
        tip_keys: ["sleep_tip_quality_check", "sleep_tip_stable_wake", "sleep_tip_clinician_sleepiness"],
        severity: "warning",
      };
    }
    return {
      hours,
      category_key: "sleep_cat_very_high",
      message_key: "sleep_msg_very_high",
      tip_keys: ["sleep_tip_log_1week", "sleep_tip_lifestyle", "sleep_tip_medical_eval"],
      severity: "danger",
    };
  }

  function analyzeWater(weightKg) {
    if (!(weightKg >= 10.0 && weightKg <= 300.0)) {
      throw new ValidationError("err_water_weight_range", "Weight 10-300 kg.", { min: 10, max: 300 });
    }
    return {
      weight_kg: weightKg,
      liters: roundN(weightKg * 0.033, 2),
      tip_keys: ["water_tip_even", "water_tip_exercise", "water_tip_urine"],
      severity: "info",
    };
  }

  return {
    ValidationError,
    computeZscoreUnadjusted,
    computeZscoreAdjusted,
    zscoreToPercentile,
    analyzePediatricGrowth,
    analyzeBmi,
    analyzeSleep,
    analyzeWater,
  };
});
