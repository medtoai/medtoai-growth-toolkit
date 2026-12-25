"""Key-based localization (TR, EN, FI) and formatted output helpers."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from .core.bmi import BMIResult
from .core.errors import ValidationError
from .core.pediatric_growth import (
    IndicatorResult,
    PediatricGrowthResult,
    get_who_data_metadata,
)
from .core.sleep import SleepInsight
from .core.water import WaterInsight

SUPPORTED_LANGUAGES = ("TR", "EN", "FI")
DEFAULT_LANGUAGE = "TR"

TRANSLATIONS: dict[str, dict[str, str]] = {
    "TR": {
        "win_title": "Health Micro-Insights — Aile Hekimliği Klinik Analizörü (WHO)",
        "header": "Health Micro-Insights",
        "sub": "Yalnızca eğitim ve bilgilendirme amaçlıdır — tıbbi cihaz değildir; tanı, tedavi ve sevk kararı hekime aittir.",
        "legal_banner": "Yasal Uyarı: Sadece bilgilendirme ve eğitim amaçlıdır (tıbbi cihaz değildir). Tüm klinik karar ve sorumluluk ilgili hekime aittir.",
        "tab_pediatric": "Çocuk Büyüme (0–19 Yaş)",
        "tab_bmi": "Yetişkin VKİ",
        "tab_sleep": "Uyku Değerlendirmesi",
        "tab_water": "Su Tüketimi",
        "footer": "İpucu: Ondalıklar için nokta veya virgül kullanabilirsiniz (70.5 / 70,5). Enter ile hesaplayabilirsiniz.",
        "lbl_inputs": "Girdi Parametreleri",
        "lbl_result": "Analiz Sonucu",
        "lbl_height": "Boy (cm):",
        "lbl_weight": "Kilo (kg):",
        "lbl_sleep_hours": "Uyku Süresi (Saat):",
        "btn_calc": "Hesapla",
        "btn_clear": "Temizle",
        "btn_analyze": "Analiz Et",
        "btn_estimate": "Hesapla",
        "btn_copy_ahbs": "AHBS Notu Kopyala",
        "btn_copied": "Kopyalandı ✓",
        "btn_sources": "Veri Kaynağı & Yasal Uyarı",
        "err_title": "Girdi Hatası",
        "field_height": "Boy",
        "field_weight": "Kilo",
        "field_sleep": "Uyku süresi",
        "field_birth_date": "Doğum tarihi",
        "field_age_years": "Yaş (Yıl)",
        "field_age_months": "Yaş (Ay)",
        "field_head_circ": "Baş çevresi",
        "field_ga_weeks": "Doğum haftası",
        "field_mother_height": "Anne boyu",
        "field_father_height": "Baba boyu",
        "field_prev_height": "Önceki boy",
        "field_prev_months": "Önceki ölçüm süresi (ay)",
        # Validation errors
        "err_empty": "{field} boş bırakılamaz.",
        "err_number": "{field} geçerli bir sayı olmalıdır.",
        "err_date_format": "{field} geçerli bir tarih olmalıdır (GG.AA.YYYY veya YYYY-AA-GG).",
        "err_bmi_weight_range": "Kilo {min} ile {max} kg arasında olmalıdır.",
        "err_bmi_height_range": "Boy {min} ile {max} cm arasında olmalıdır.",
        "err_sleep_range": "Uyku süresi {min} ile {max} saat arasında olmalıdır.",
        "err_water_weight_range": "Kilo {min} ile {max} kg arasında olmalıdır.",
        "err_ped_sex": "Lütfen cinsiyet seçin (Erkek veya Kız).",
        "err_ped_birth_future": "Doğum tarihi bugünden sonra olamaz.",
        "err_ped_age_required": "Lütfen doğum tarihi veya yaş (yıl/ay) girin.",
        "err_ped_age_range": "Yaş 0 ile 19 yıl (0–228 ay) arasında olmalıdır. (Doğum yılı/tarihi girmek için 'Doğum Tarihi' seçeneğini kullanın.)",
        "err_ped_height_range": "Boy/uzunluk {min} ile {max} cm arasında olmalıdır.",
        "err_ped_weight_range": "Kilo {min} ile {max} kg arasında olmalıdır.",
        "err_ped_hc_range": "Baş çevresi {min} ile {max} cm arasında olmalıdır.",
        "err_ped_ga_range": "Doğum haftası {min} ile {max} hafta arasında olmalıdır.",
        "err_ped_parent_height": "Ebeveyn boyu {min} ile {max} cm arasında olmalıdır.",
        "err_ped_both_parents": "Genetik hedef boy için anne ve baba boyunun ikisi de girilmelidir.",
        "err_ped_both_prev": "Büyüme hızı için hem önceki boy hem kaç ay önce olduğu girilmelidir.",
        "err_ped_prev_interval": "Önceki ölçüm süresi 0'dan büyük ve çocuğun yaşından küçük/eşit olmalıdır.",
        "err_generic": "İşlem sırasında bir hata oluştu. Lütfen girdi değerlerini kontrol edin.",
        # Adult BMI / Sleep / Water result labels
        "res_bmi": "VKİ",
        "res_category": "Kategori",
        "res_category_who": "Kategori (WHO Yetişkin)",
        "res_interpretation": "Açıklama",
        "res_healthy_range": "Sağlıklı kilo aralığı (VKİ 18.5–24.9)",
        "res_sleep": "Uyku",
        "res_hours_unit": "saat",
        "res_summary": "Özet",
        "res_tips": "Tavsiyeler",
        "res_water_need": "Tahmini günlük su ihtiyacı",
        "res_water_badge": "Günlük Hidrasyon Tahmini",
        "res_placeholder": "Sonuç burada görüntülenecektir.",
        # BMI categories & interpretations
        "cat_underweight": "Zayıf",
        "cat_normal": "Normal Kilo",
        "cat_overweight": "Fazla Kilolu",
        "cat_obese_1": "1. Derece Obezite",
        "cat_obese_2": "2. Derece Obezite",
        "cat_obese_3": "3. Derece Obezite",
        "interp_underweight": "VKİ, WHO yetişkin sağlıklı aralığının (18.5–24.9) altındadır.",
        "interp_normal": "VKİ, WHO yetişkin sağlıklı aralığındadır (18.5–24.9).",
        "interp_overweight": "VKİ, WHO yetişkin sağlıklı aralığının (18.5–24.9) üzerindedir.",
        "interp_obese_1": "VKİ, WHO 1. derece obezite (30.0–34.9) aralığındadır.",
        "interp_obese_2": "VKİ, WHO 2. derece obezite (35.0–39.9) aralığındadır.",
        "interp_obese_3": "VKİ, WHO 3. derece obezite (40.0 ve üzeri) aralığındadır.",
        # Sleep categories (5 levels)
        "sleep_cat_very_low": "Çok Düşük",
        "sleep_cat_low": "Düşük",
        "sleep_cat_recommended": "Önerilen Aralıkta",
        "sleep_cat_high": "Yüksek",
        "sleep_cat_very_high": "Çok Yüksek",
        # Sleep messages
        "sleep_msg_very_low": "Uyku süreniz çok düşük. Bu düzey genellikle dikkat azalması ve yetersiz toparlanma ile ilişkilidir.",
        "sleep_msg_low": "Yetişkinler için genel önerilen aralığın (7–9 saat) altındasınız. Yorgunluk veya odaklanma azalması hissedebilirsiniz.",
        "sleep_msg_recommended": "Harika — Bu süre yetişkinler için genel olarak önerilen uyku aralığındadır (7–9 saat).",
        "sleep_msg_high": "Uyku süreniz ortalamanın biraz üzerinde. Dinlenmiş hissediyorsanız sorun olmayabilir; aksi hâlde uyku kalitesini değerlendirin.",
        "sleep_msg_very_high": "Çok uzun uyku süreleri bazen düşük uyku kalitesi veya başka etkenlerle ilişkili olabilir. Sık tekrarlıyorsa değerlendirmek faydalı olabilir.",
        # Sleep tips (all 15 distinct tips)
        "sleep_tip_consistent_7days": "7 gün boyunca sabit bir yatma ve uyanma saati deneyin.",
        "sleep_tip_caffeine": "Yatmadan 6–8 saat önce kafein tüketiminden kaçının.",
        "sleep_tip_screens": "Uyumadan 60 dakika önce parlak ekran kullanımını azaltın.",
        "sleep_tip_earlier": "Yatma saatinizi birkaç gece için 15–30 dakika öne çekin.",
        "sleep_tip_environment": "Yatak odasını serin, karanlık ve sessiz tutun.",
        "sleep_tip_meals": "Sık uyanıyorsanız gece geç saatlerde ağır yemeklerden kaçının.",
        "sleep_tip_schedule": "Hafta sonları da dahil olmak üzere uyku düzeninizi sabit tutun.",
        "sleep_tip_daylight": "Mümkünse sabahları gün ışığı alın.",
        "sleep_tip_tired": "Hâlâ yorgun hissediyorsanız uyku kalitenizi takip edin (horlama, uyanmalar, stres).",
        "sleep_tip_quality_check": "Düşük uyku kalitesi belirtilerini gözden geçirin (sık uyanma, horlama).",
        "sleep_tip_stable_wake": "Sabit bir uyanma saati deneyip sürenin dengelenip dengelenmediğini gözlemleyin.",
        "sleep_tip_clinician_sleepiness": "Gündüz uykululuğu devam ediyorsa bir sağlık uzmanıyla görüşmeyi düşünün.",
        "sleep_tip_log_1week": "1 haftalık uyku günlüğü tutun (yatma saati, uyanma saati, şekerlemeler).",
        "sleep_tip_lifestyle": "Yaşam tarzı faktörlerini değerlendirin (stres, hareketsizlik, ruh hâli).",
        "sleep_tip_medical_eval": "Yorgunlukla birlikte sürekli devam ediyorsa tıbbi değerlendirme almayı düşünün.",
        # Water
        "water_msg_template": "Tahmini günlük su ihtiyacınız yaklaşık {liters} litredir. Bu genel bir kılavuzdur; aktivite, iklim ve sağlık durumuna göre değişebilir.",
        "water_tip_even": "Su tüketimini gün içine eşit şekilde yayın.",
        "water_tip_exercise": "Egzersiz yaparken veya sıcak havalarda su alımını artırın.",
        "water_tip_urine": "İdrar renginizi kontrol edin: açık sarı renk genellikle yeterli hidrasyonu gösterir.",
        # Pediatric Growth UI labels
        "ped_sec_basic": "Çocuk Ölçümleri (Zorunlu)",
        "ped_sec_optional": "Opsiyonel Klinik Bilgiler (Hedef Boy, Büyüme Hızı, Prematüre)",
        "ped_sec_visual": "WHO Z-Skor (SDS) Görsel Dağılımı (-3 SD ↔ +3 SD)",
        "ped_lbl_sex": "Cinsiyet:",
        "ped_sex_m": "Erkek",
        "ped_sex_f": "Kız",
        "ped_lbl_age_mode": "Yaş Girişi:",
        "ped_mode_ym": "Yaş (Yıl + Ay)",
        "ped_mode_dob": "Doğum Tarihi",
        "ped_lbl_years": "Yaş (Yıl, 0–19):",
        "ped_lbl_months": "Ek Ay (0–11):",
        "ped_lbl_dob": "Doğum Tarihi (GG.AA.YYYY):",
        "ped_lbl_height": "Boy / Uzunluk (cm):",
        "ped_lbl_weight": "Kilo (kg):",
        "ped_lbl_pos": "Ölçüm Pozisyonu:",
        "ped_pos_auto": "Otomatik (WHO)",
        "ped_pos_lying": "Yatarak (Uzunluk)",
        "ped_pos_standing": "Ayakta (Boy)",
        "ped_lbl_hc": "Baş Çevresi (cm, 0–5y):",
        "ped_lbl_ga": "Doğum Haftası (<37h):",
        "ped_lbl_mother": "Anne Boyu (cm):",
        "ped_lbl_father": "Baba Boyu (cm):",
        "ped_lbl_prev_h": "Önceki Boy (cm):",
        "ped_lbl_prev_m": "Kaç Ay Önce:",
        # Pediatric indicators & statuses
        "ped_ind_haz": "Yaşa Göre Boy",
        "ped_ind_waz": "Yaşa Göre Ağırlık",
        "ped_ind_baz": "Yaşa Göre VKİ",
        "ped_ind_whz": "Boya Göre Ağırlık",
        "ped_ind_hcz": "Baş Çevresi",
        "ped_stat_normal": "Normal aralıkta",
        "ped_stat_haz_short": "Kısa boy (<-2 SD)",
        "ped_stat_haz_severe_short": "Ağır kısa boy (<-3 SD)",
        "ped_stat_haz_tall": "Uzun boy (>+2 SD)",
        "ped_stat_haz_very_tall": "Belirgin uzun boy (>+2.5 SD)",
        "ped_stat_waz_low": "Düşük kilolu (<-2 SD)",
        "ped_stat_waz_severe_low": "Ağır düşük kilolu (<-3 SD)",
        "ped_stat_waz_high": "Yüksek ağırlık (>+2 SD)",
        "ped_stat_baz_thin": "Zayıf (<-2 SD)",
        "ped_stat_baz_severe_thin": "Ağır zayıf (<-3 SD)",
        "ped_stat_baz_risk_overweight": "Fazla kilo riski (+1..+2 SD)",
        "ped_stat_baz_overweight": "Fazla kilolu",
        "ped_stat_baz_obese": "Obez",
        "ped_stat_hcz_micro": "Mikrosefali şüphesi (<-2 SD)",
        "ped_stat_hcz_severe_micro": "Ağır mikrosefali (<-3 SD)",
        "ped_stat_hcz_macro": "Makrosefali şüphesi (>+2 SD)",
        "ped_stat_hcz_severe_macro": "Ağır makrosefali (>+3 SD)",
        # Pediatric report sections
        "ped_rep_patient": "Hasta Özeti",
        "ped_rep_age": "Yaş",
        "ped_rep_corrected_age": "Prematüre düzeltilmiş yaş ({ga:.1f} hf)",
        "ped_rep_std_2006": "WHO Çocuk Büyüme Standartları (2006, 0–5 yaş)",
        "ped_rep_std_2007": "WHO Büyüme Referansı (2007, 5–19 yaş)",
        "ped_rep_height_adj": "WHO 24 ay pozisyon standartlaştırması uygulandı ({adj:+.1f} cm → {std:.1f} cm).",
        "ped_rep_waz_note_10y": "Not: WHO 10 yaş (120 ay) üzerinde Yaşa Göre Ağırlık yerine Yaşa Göre VKİ kullanımını önerir.",
        "ped_rep_anthro": "WHO Antropometrik Değerlendirme",
        "ped_rep_target_title": "Genetik Hedef Boy (Tanner — 'Çocuğum kısa mı kalacak?')",
        "ped_rep_target_line": "Tahmini hedef boy: {target} cm (aralık: {rmin}–{rmax} cm) | Hedef SDS: {tsds:+.2f} | Çocuğun boyu ile fark: {delta:+.2f} SD",
        "ped_rep_target_aligned": "Yorum: Çocuğun mevcut boy SDS'si anne-baba genetik potansiyeli ile uyumludur (fark 1.5 SD içinde).",
        "ped_rep_target_below": "Yorum: Çocuğun mevcut boyu genetik hedef potansiyelinin belirgin altındadır.",
        "ped_rep_target_above": "Yorum: Çocuğun mevcut boyu genetik hedef potansiyelinin belirgin üzerindedir.",
        "ped_rep_vel_title": "Büyüme Hızı (Önceki Ölçüm Karşılaştırması)",
        "ped_rep_vel_line": "{months} aylık aralıkta yıllık büyüme hızı: {vel:.1f} cm/yıl | Boy SDS değişimi: {prev_sds:+.2f} → {curr_sds:+.2f} (Δ {delta:+.2f} SD)",
        "ped_rep_vel_expected": "Yaş grubu için beklenen alt sınır: ≥ {min_v:.1f} cm/yıl",
        "ped_rep_vel_short_warn": "Uyarı: Ölçüm aralığı 3 aydan kısa olduğundan yıllık büyüme hızı yanıltıcı olabilir; 6–12 aylık aralık önerilir.",
        "ped_rep_ref_title": "Klinik Sevk & İzlem Değerlendirmesi",
        "ped_ref_routine": "Rutin ASM İzlemi Uygun",
        "ped_ref_close": "Yakın ASM İzlemi Önerilir (3–6 Ay)",
        "ped_ref_refer": "İleri Merkez (Pediatri / Çocuk Endokrinoloji) Değerlendirmesi Önerilir",
        "ped_ref_routine_note": "Ölçümler WHO sağlıklı sınırları içindedir; kırmızı bayrak saptanmadı. Rutin yaşa uygun ASM izlemine devam edilebilir.",
        "ped_ref_close_note": "Sınırda bulgu saptandı. 3–6 ay içinde tekrar ölçümle büyüme hızı izlenmeli; klinik değerlendirmeye göre beslenme/temel tarama düşünülebilir.",
        "ped_ref_refer_note": "Aşağıdaki kırmızı bayrak kriteri(leri) nedeniyle ileri pediatrik / çocuk endokrinoloji değerlendirmesi düşünülmelidir:",
        "ped_rep_source_footer": "Kaynak: {standard} (Resmi WHO LMS tabloları). Klinik karar destek amaçlıdır; Türkiye'de Neyzi (2015) referansı ile küçük farklar olabilir.",
        # Red flag descriptions
        "flag_implausible_measurement": "Ölçüm aşırı uç değerde (WHO veri doğrulama bayrağı) — boy/kilo/yaş girişini tekrar kontrol edin!",
        "flag_short_stature": "Boy SDS < -2.0 (< 2.3. persentil): Kısa boy kriteri — pediatri / çocuk endokrinoloji değerlendirmesi önerilir.",
        "flag_borderline_short": "Boy SDS -2.0 ile -1.5 arasında (sınırda kısa): 3–6 ay arayla büyüme hızı yakından izlenmelidir.",
        "flag_extreme_tall": "Belirgin uzun boy (> +2.5 SD veya genetik hedefin >1.5 SD üstü): İleri endokrin/genetik değerlendirme düşünülmelidir.",
        "flag_target_gap_severe": "Çocuğun boy SDS'si genetik hedef boy SDS'sinin > 2.0 SD altında: Genetik potansiyelden ciddi sapma (sevk kriteri).",
        "flag_target_gap_moderate": "Çocuğun boy SDS'si genetik hedef boy SDS'sinin 1.5–2.0 SD altında: Yakın izlem ve altta yatan neden araştırması önerilir.",
        "flag_low_velocity": "Yıllık boy büyüme hızı yaş grubuna göre beklenen alt sınırın altında.",
        "flag_height_sds_drop": "Boy SDS'sinde ≥ 0.5 SD gerileme (persentil kanallarını aşağı kesme): Önemli kırmızı bayrak.",
        "flag_short_interval_velocity": "Önceki ölçüm aralığı 3 aydan kısa; güvenilir hız için ≥ 6 aylık aralıkla tekrar değerlendirin.",
        "flag_short_and_obese": "Kısa/sınırda kısa boy + Obezite birlikteliği: Endokrin patoloji (hipotiroidi, büyüme hormonu eksikliği, Cushing) açısından öncelikli sevk kriteri!",
        "flag_obesity": "VKİ obezite sınırında: Metabolik/endokrin değerlendirme ve beslenme-yaşam tarzı yönlendirmesi önerilir.",
        "flag_overweight": "VKİ fazla kilolu aralığında: Beslenme ve fiziksel aktivite danışmanlığı ile yakın izlem önerilir.",
        "flag_severe_underweight": "Ağır zayıflık / malnütrisyon (<-3 SD): Öncelikli pediatrik değerlendirme önerilir.",
        "flag_moderate_underweight": "Zayıflık / düşük ağırlık (<-2 SD): Beslenme değerlendirmesi, anemi/çölyak/enfeksiyon taraması ve yakın izlem önerilir.",
        "flag_head_circ_abnormal": "Baş çevresi normal sınırların (<-2 SD veya >+2 SD) dışında: Pediatrik / çocuk nöroloji değerlendirmesi düşünülmelidir.",
        # Provenance & Legal dialog
        "prov_title": "Veri Kaynağı, Güvenilirlik ve Yasal Uyarı",
        "prov_body": (
            "1. RESMİ VERİ KAYNAKLARI (Sıfır Tahmin — Birebir WHO Tabloları)\n"
            "• 0–5 Yaş (0–1826 gün): WHO Child Growth Standards (2006)\n"
            "  Kaynak: github.com/WorldHealthOrganization/anthro (commit: {sha_0_5})\n"
            "  Tablolar: Boy/Uzunluk, Ağırlık, VKİ, Baş Çevresi, Boya Göre Ağırlık.\n\n"
            "• 5–19 Yaş (60–228 ay): WHO Growth Reference Data (2007)\n"
            "  Kaynak: github.com/WorldHealthOrganization/anthroplus (commit: {sha_5_19})\n"
            "  Tablolar: Boy (5–19y), Ağırlık (5–10y), VKİ (5–19y).\n\n"
            "2. HESAPLAMA YÖNTEMİ & DOĞRULAMA\n"
            "• Z-Skor (SDS): Resmi WHO LMS Box-Cox formülü uygulanır. Ağırlık, VKİ ve Boya Göre Ağırlıkta "
            "|Z| > 3 için WHO'nun zorunlu kuyruk düzeltmesi (SD3/SD23 ekstrapolasyonu) kullanılır.\n"
            "• 24 Ay Pozisyon Kuralı: WHO standardı gereği <24 ay ayakta ölçüme +0.7 cm, ≥24 ay yatarak ölçüme -0.7 cm uygulanır.\n"
            "• Genetik Hedef Boy: Tanner formülü — Erkek: (Anne+Baba+13)/2 ± 8.5 cm; Kız: (Anne+Baba-13)/2 ± 8.5 cm.\n"
            "• Çift Kontrol: Motor, WHO'nun resmi 915 çocukluk doğrulama veri setindeki 2.084 referans Z-skoru ile "
            "karşılaştırılmış ve maksimum sapma 0.00 SD olarak doğrulanmıştır.\n\n"
            "3. GÜVENİLİRLİK & KLİNİK NOT\n"
            "• WHO 0–5 yaş tabloları uluslararası büyüme 'standardı', 5–19 yaş tabloları ise 'referansı'dır.\n"
            "• Türkiye'de yaygın kullanılan Neyzi (2015) ulusal referansları ile özellikle ergenlik döneminde "
            "küçük farklılıklar (1–2 cm) görülebilir.\n\n"
            "4. YASAL SORUMLULUK REDDİ & TELİF HAKKI\n"
            "• Bu yazılım yalnızca eğitim, bilgilendirme ve ticari olmayan değerlendirme amaçlıdır; tıbbi cihaz (AB MDR / FDA / TİTCK) DEĞİLDİR ve gerçek klinik bakım/hasta yönetiminde kullanılamaz.\n"
            "• Yazılım 'olduğu gibi' (AS IS) ve açık veya zımni herhangi bir garanti verilmeksizin sunulmaktadır.\n"
            "• Her türlü tanı, tedavi, reçete ve sevk kararı ile doğabilecek klinik sorumluluk tamamen lisanslı sağlık profesyoneline aittir. "
            "Lisans Veren, bu yazılımın kullanımından veya hatalı kullanımından doğabilecek doğrudan ya da dolaylı zararlardan sorumlu tutulamaz.\n"
            "• Uygulama %100 çevrimdışı çalışır; yazılıma gerçek hasta adı, kimlik numarası veya kişiyi tanımlayabilecek gerçek sağlık verileri girilmemelidir.\n"
            "• Lisans: Tüm Hakları Saklıdır — yalnızca değiştirilmemiş kopyanın kişisel/eğitimsel ve ticari olmayan denemesine izin verilir; değişiklik, yeniden dağıtım ve ticari kullanım yazılı izin gerektirir.\n\n"
            "Telif Hakkı: © 2026 Mehmet Said Gözel (@medtoai). Tüm Hakları Saklıdır.\n"
            "GitHub: https://github.com/medtoai/medtoai-growth-toolkit  |  Lisans: Ticari Olmayan, Değiştirilemez (All Rights Reserved)"
        ),
        # First-launch clickwrap consent dialog
        "consent_title": "Kullanım Koşulları, Lisans ve Tıbbi Sorumluluk Reddi",
        "consent_banner": "DİKKAT: Bu yazılım tıbbi cihaz DEĞİLDİR — yalnızca eğitim, bilgilendirme ve ticari olmayan değerlendirme amaçlıdır.",
        "consent_body": (
            "Health Micro-Insights — Kullanım Koşulları ve Tıbbi Sorumluluk Reddi\n"
            "Telif Hakkı (c) 2026 Mehmet Said Gözel (@medtoai). Tüm Hakları Saklıdır.\n\n"
            "1. TIBBİ SORUMLULUK REDDİ\n"
            "• Bu Yazılım yalnızca eğitim, bilgilendirme ve değerlendirme amaçlı sunulmaktadır.\n"
            "• Tıbbi cihaz DEĞİLDİR (AB MDR, FDA, TİTCK veya diğer herhangi bir tıbbi cihaz düzenlemesi kapsamında onaylı değildir) "
            "ve tıbbi tavsiye, klinik karar desteği, teşhis, prognoz veya tedavi sağlamaz.\n"
            "• Gerçek klinik bakım veya hasta yönetimi amacıyla KULLANILAMAZ. Tüm klinik kararlar, teşhisler, tedaviler ve sevkler "
            "yalnızca lisanslı sağlık profesyonelinin sorumluluğundadır.\n\n"
            "2. LİSANS KOŞULLARI (TİCARİ OLMAYAN, DEĞİŞTİRİLEMEZ)\n"
            "• Yalnızca değiştirilmemiş kopyanın kişisel, eğitimsel, akademik veya ticari olmayan değerlendirme/deneme amaçlı "
            "kullanımına izin verilir.\n"
            "• Lisans Veren'in yazılı izni olmaksızın yazılımı değiştirmek, türev eser oluşturmak, yeniden dağıtmak, paylaşmak, "
            "satmak veya herhangi bir ticari/kurumsal/klinik üretim amacıyla kullanmak YASAKTIR.\n"
            "• Ticari veya kurumsal lisans talepleri için GitHub (@medtoai) üzerinden iletişime geçiniz.\n\n"
            "3. GERÇEK HASTA VERİSİ YASAĞI\n"
            "• Bu Yazılım gerçek kişisel sağlık verilerinin işlenmesi için tasarlanmamıştır. Yazılıma gerçek hasta adı, "
            "kimlik numarası veya kişiyi tanımlayabilecek gerçek sağlık verileri GİRMEYİNİZ.\n\n"
            "4. GARANTİ REDDİ VE SORUMLULUK SINIRLAMASI\n"
            "• Yazılım 'OLDUĞU GİBİ' (AS IS) ve hiçbir garanti verilmeksizin sunulmaktadır. Lisans Veren, yazılımın kullanımından "
            "veya hatalı kullanımından doğabilecek doğrudan ya da dolaylı hiçbir zarar, yaralanma veya kayıptan sorumlu tutulamaz.\n\n"
            "Tam lisans metni (EN / TR / FI) için LICENSE dosyasına bakınız."
        ),
        "consent_checkbox": "Yukarıdaki Lisans Koşullarını, Gerçek Hasta Verisi Yasağını ve Tıbbi Sorumluluk Reddini okudum, anladım ve kabul ediyorum.",
        "consent_accept": "Kabul Et ve Devam Et",
        "consent_decline": "Reddet ve Çık",
    },
    "EN": {
        "win_title": "Health Micro-Insights — Family Medicine Clinical Toolkit (WHO)",
        "header": "Health Micro-Insights",
        "sub": "Educational & informational only — not a medical device; all clinical decisions remain the physician's responsibility.",
        "legal_banner": "Legal Notice: Educational & informational only (not a medical device). All clinical decisions and liability remain solely with the clinician.",
        "tab_pediatric": "Child Growth (0–19y)",
        "tab_bmi": "Adult BMI",
        "tab_sleep": "Sleep Assessment",
        "tab_water": "Water Intake",
        "footer": "Tip: Use dot or comma for decimals (70.5 / 70,5). Press Enter to calculate.",
        "lbl_inputs": "Inputs",
        "lbl_result": "Result",
        "lbl_height": "Height (cm):",
        "lbl_weight": "Weight (kg):",
        "lbl_sleep_hours": "Sleep hours (last night):",
        "btn_calc": "Calculate",
        "btn_clear": "Clear",
        "btn_analyze": "Analyze",
        "btn_estimate": "Estimate",
        "btn_copy_ahbs": "Copy Clinical Note",
        "btn_copied": "Copied ✓",
        "btn_sources": "Sources & Legal Notice",
        "err_title": "Input Error",
        "field_height": "Height",
        "field_weight": "Weight",
        "field_sleep": "Sleep hours",
        "field_birth_date": "Birth date",
        "field_age_years": "Age (Years)",
        "field_age_months": "Age (Months)",
        "field_head_circ": "Head circumference",
        "field_ga_weeks": "Gestational age",
        "field_mother_height": "Mother height",
        "field_father_height": "Father height",
        "field_prev_height": "Previous height",
        "field_prev_months": "Months elapsed",
        # Validation errors
        "err_empty": "{field} cannot be empty.",
        "err_number": "{field} must be a valid number.",
        "err_date_format": "{field} must be a valid date (DD.MM.YYYY or YYYY-MM-DD).",
        "err_bmi_weight_range": "Weight must be between {min} and {max} kg.",
        "err_bmi_height_range": "Height must be between {min} and {max} cm.",
        "err_sleep_range": "Sleep hours must be between {min} and {max}.",
        "err_water_weight_range": "Weight must be between {min} and {max} kg.",
        "err_ped_sex": "Please select sex (Boy or Girl).",
        "err_ped_birth_future": "Birth date cannot be in the future.",
        "err_ped_age_required": "Please enter birth date or age (years/months).",
        "err_ped_age_range": "Age must be between 0 and 19 years (0–228 months). (To enter a birth year/date, select 'Birth Date'.)",
        "err_ped_height_range": "Height/length must be between {min} and {max} cm.",
        "err_ped_weight_range": "Weight must be between {min} and {max} kg.",
        "err_ped_hc_range": "Head circumference must be between {min} and {max} cm.",
        "err_ped_ga_range": "Gestational age must be between {min} and {max} weeks.",
        "err_ped_parent_height": "Parental height must be between {min} and {max} cm.",
        "err_ped_both_parents": "Please enter both mother and father heights for genetic target height.",
        "err_ped_both_prev": "Please enter both previous height and months elapsed for growth velocity.",
        "err_ped_prev_interval": "Elapsed months must be greater than 0 and not exceed the child's age.",
        "err_generic": "An error occurred while processing the input. Please check the entered values.",
        # Adult BMI / Sleep / Water result labels
        "res_bmi": "BMI",
        "res_category": "Category",
        "res_category_who": "Category (WHO Adult)",
        "res_interpretation": "Interpretation",
        "res_healthy_range": "Healthy weight range (BMI 18.5–24.9)",
        "res_sleep": "Sleep",
        "res_hours_unit": "hours",
        "res_summary": "Summary",
        "res_tips": "Quick tips",
        "res_water_need": "Estimated daily water need",
        "res_water_badge": "Daily Hydration Estimate",
        "res_placeholder": "Your analysis result will appear here.",
        # BMI categories & interpretations
        "cat_underweight": "Underweight",
        "cat_normal": "Normal weight",
        "cat_overweight": "Overweight",
        "cat_obese_1": "Obese (Class I)",
        "cat_obese_2": "Obese (Class II)",
        "cat_obese_3": "Obese (Class III)",
        "interp_underweight": "BMI is below the WHO adult healthy range (18.5–24.9).",
        "interp_normal": "BMI is within the WHO adult healthy range (18.5–24.9).",
        "interp_overweight": "BMI is above the WHO adult healthy range (18.5–24.9).",
        "interp_obese_1": "BMI indicates WHO obesity class I (30.0–34.9).",
        "interp_obese_2": "BMI indicates WHO obesity class II (35.0–39.9).",
        "interp_obese_3": "BMI indicates WHO obesity class III (40.0 and above).",
        # Sleep categories (5 levels)
        "sleep_cat_very_low": "Very Low",
        "sleep_cat_low": "Low",
        "sleep_cat_recommended": "Recommended Range",
        "sleep_cat_high": "High",
        "sleep_cat_very_high": "Very High",
        # Sleep messages
        "sleep_msg_very_low": "Your sleep duration is very low. This level is commonly linked with reduced alertness and recovery.",
        "sleep_msg_low": "You are below the typical adult range (7–9 hours). You may feel more fatigue or reduced focus.",
        "sleep_msg_recommended": "Great — this is within the commonly recommended adult sleep range (7–9 hours).",
        "sleep_msg_high": "Your sleep duration is on the higher side. If you feel refreshed, it may be fine; otherwise, consider sleep quality.",
        "sleep_msg_very_high": "Very long sleep duration can sometimes be associated with low-quality sleep or other factors. If frequent, consider checking.",
        # Sleep tips (all 15 distinct tips)
        "sleep_tip_consistent_7days": "Try a consistent bedtime and wake time for 7 days.",
        "sleep_tip_caffeine": "Avoid caffeine 6–8 hours before bedtime.",
        "sleep_tip_screens": "Reduce bright screens 60 minutes before sleep.",
        "sleep_tip_earlier": "Shift bedtime earlier by 15–30 minutes for a few nights.",
        "sleep_tip_environment": "Keep the bedroom cool, dark, and quiet.",
        "sleep_tip_meals": "If you wake up often, avoid heavy meals late at night.",
        "sleep_tip_schedule": "Keep your schedule consistent even on weekends.",
        "sleep_tip_daylight": "Get daylight exposure in the morning if possible.",
        "sleep_tip_tired": "If you still feel tired, track quality (snoring, awakenings, stress).",
        "sleep_tip_quality_check": "Check for poor sleep quality (frequent awakenings, snoring).",
        "sleep_tip_stable_wake": "Try a stable wake-up time and see if duration normalizes.",
        "sleep_tip_clinician_sleepiness": "If daytime sleepiness persists, consider discussing it with a clinician.",
        "sleep_tip_log_1week": "Keep a 1-week sleep log (bedtime, wake time, naps).",
        "sleep_tip_lifestyle": "Assess lifestyle factors (stress, inactivity, mood).",
        "sleep_tip_medical_eval": "If this is persistent with fatigue, consider medical evaluation.",
        # Water
        "water_msg_template": "Estimated daily water need is about {liters} liters. This is a general guideline and may vary with activity, climate, and health.",
        "water_tip_even": "Spread water intake evenly throughout the day.",
        "water_tip_exercise": "Increase intake during exercise or hot weather.",
        "water_tip_urine": "Check urine color: pale yellow usually indicates adequate hydration.",
        # Pediatric Growth UI labels
        "ped_sec_basic": "Child Measurements (Required)",
        "ped_sec_optional": "Optional Clinical Inputs (Target Height, Velocity, Prematurity)",
        "ped_sec_visual": "WHO Z-Score (SDS) Visual Distribution (-3 SD ↔ +3 SD)",
        "ped_lbl_sex": "Sex:",
        "ped_sex_m": "Boy",
        "ped_sex_f": "Girl",
        "ped_lbl_age_mode": "Age Input:",
        "ped_mode_ym": "Age (Years + Months)",
        "ped_mode_dob": "Birth Date",
        "ped_lbl_years": "Age (Years, 0–19):",
        "ped_lbl_months": "Months (0–11):",
        "ped_lbl_dob": "Birth Date (DD.MM.YYYY):",
        "ped_lbl_height": "Height / Length (cm):",
        "ped_lbl_weight": "Weight (kg):",
        "ped_lbl_pos": "Measure Position:",
        "ped_pos_auto": "Auto (WHO)",
        "ped_pos_lying": "Lying (Length)",
        "ped_pos_standing": "Standing (Height)",
        "ped_lbl_hc": "Head Circ. (cm, 0–5y):",
        "ped_lbl_ga": "Gestational Wks (<37):",
        "ped_lbl_mother": "Mother Height (cm):",
        "ped_lbl_father": "Father Height (cm):",
        "ped_lbl_prev_h": "Previous Height (cm):",
        "ped_lbl_prev_m": "Months Ago:",
        # Pediatric indicators & statuses
        "ped_ind_haz": "Height-for-Age",
        "ped_ind_waz": "Weight-for-Age",
        "ped_ind_baz": "BMI-for-Age",
        "ped_ind_whz": "Weight-for-Length/Height",
        "ped_ind_hcz": "Head Circumference",
        "ped_stat_normal": "Normal range",
        "ped_stat_haz_short": "Short stature (<-2 SD)",
        "ped_stat_haz_severe_short": "Severe short stature (<-3 SD)",
        "ped_stat_haz_tall": "Tall stature (>+2 SD)",
        "ped_stat_haz_very_tall": "Markedly tall (>+2.5 SD)",
        "ped_stat_waz_low": "Underweight (<-2 SD)",
        "ped_stat_waz_severe_low": "Severely underweight (<-3 SD)",
        "ped_stat_waz_high": "High weight-for-age (>+2 SD)",
        "ped_stat_baz_thin": "Thinness / Wasted (<-2 SD)",
        "ped_stat_baz_severe_thin": "Severe thinness / wasted (<-3 SD)",
        "ped_stat_baz_risk_overweight": "Risk of overweight (+1..+2 SD)",
        "ped_stat_baz_overweight": "Overweight",
        "ped_stat_baz_obese": "Obese",
        "ped_stat_hcz_micro": "Suspected microcephaly (<-2 SD)",
        "ped_stat_hcz_severe_micro": "Severe microcephaly (<-3 SD)",
        "ped_stat_hcz_macro": "Suspected macrocephaly (>+2 SD)",
        "ped_stat_hcz_severe_macro": "Severe macrocephaly (>+3 SD)",
        # Pediatric report sections
        "ped_rep_patient": "Patient Summary",
        "ped_rep_age": "Age",
        "ped_rep_corrected_age": "Premature corrected age ({ga:.1f} wks)",
        "ped_rep_std_2006": "WHO Child Growth Standards (2006, 0–5 years)",
        "ped_rep_std_2007": "WHO Growth Reference (2007, 5–19 years)",
        "ped_rep_height_adj": "WHO 24-month position adjustment applied ({adj:+.1f} cm → {std:.1f} cm).",
        "ped_rep_waz_note_10y": "Note: Above 10 years (120 months), WHO recommends BMI-for-age instead of Weight-for-age.",
        "ped_rep_anthro": "WHO Anthropometric Evaluation",
        "ped_rep_target_title": "Genetic Target Height (Tanner Mid-Parental Height)",
        "ped_rep_target_line": "Estimated target height: {target} cm (range: {rmin}–{rmax} cm) | Target SDS: {tsds:+.2f} | Gap from child SDS: {delta:+.2f} SD",
        "ped_rep_target_aligned": "Interpretation: Child's current height SDS aligns with parental genetic potential (within 1.5 SD).",
        "ped_rep_target_below": "Interpretation: Child's current height is notably below parental genetic potential.",
        "ped_rep_target_above": "Interpretation: Child's current height is notably above parental genetic potential.",
        "ped_rep_vel_title": "Growth Velocity (Comparison with Prior Measurement)",
        "ped_rep_vel_line": "Annualized velocity over {months} months: {vel:.1f} cm/yr | Height SDS change: {prev_sds:+.2f} → {curr_sds:+.2f} (Δ {delta:+.2f} SD)",
        "ped_rep_vel_expected": "Expected minimum for age group: ≥ {min_v:.1f} cm/yr",
        "ped_rep_vel_short_warn": "Caution: Interval < 3 months may give noisy velocity estimates; 6–12 months is preferred.",
        "ped_rep_ref_title": "Clinical Referral & Follow-up Assessment",
        "ped_ref_routine": "Routine Primary Care Follow-up Appropriate",
        "ped_ref_close": "Close Follow-up Recommended (3–6 Months)",
        "ped_ref_refer": "Specialist Evaluation Recommended (Pediatrics / Pediatric Endocrinology)",
        "ped_ref_routine_note": "Measurements fall within WHO healthy limits with no red flags detected. Continue routine age-appropriate follow-up.",
        "ped_ref_close_note": "Borderline finding(s) detected. Repeat measurements in 3–6 months to track velocity and consider baseline nutritional/clinical review.",
        "ped_ref_refer_note": "Consider referral for specialist evaluation due to the following red flag(s):",
        "ped_rep_source_footer": "Source: {standard} (Official WHO LMS tables). Decision-support only; national charts (e.g., Neyzi 2015 in Turkey) may differ slightly.",
        # Red flag descriptions
        "flag_implausible_measurement": "Extreme measurement (WHO plausibility flag) — please re-verify entered height/weight/age!",
        "flag_short_stature": "Height SDS < -2.0 (< 2.3rd percentile): Meets short stature criterion — consider pediatric/endocrinology evaluation.",
        "flag_borderline_short": "Height SDS between -2.0 and -1.5 (borderline short): Monitor growth velocity closely over 3–6 months.",
        "flag_extreme_tall": "Markedly tall stature (> +2.5 SD or > 1.5 SD above genetic target): Consider endocrine/genetic evaluation.",
        "flag_target_gap_severe": "Child's height SDS is > 2.0 SD below genetic target SDS: Significant deviation from familial potential.",
        "flag_target_gap_moderate": "Child's height SDS is 1.5–2.0 SD below genetic target SDS: Close follow-up recommended.",
        "flag_low_velocity": "Annualized height velocity is below the expected lower threshold for age.",
        "flag_height_sds_drop": "Height SDS dropped by ≥ 0.5 SD (crossing percentiles downward): Important clinical red flag.",
        "flag_short_interval_velocity": "Interval between measurements is < 3 months; re-evaluate over ≥ 6 months for reliable velocity.",
        "flag_short_and_obese": "Short/borderline-short stature combined with obesity: Priority red flag for endocrine causes (hypothyroidism, GHD, Cushing).",
        "flag_obesity": "BMI in obese range: Recommend metabolic/endocrine assessment and lifestyle/nutrition guidance.",
        "flag_overweight": "BMI in overweight range: Recommend nutrition/activity counseling and close follow-up.",
        "flag_severe_underweight": "Severe wasting / underweight (<-3 SD): Priority pediatric evaluation recommended.",
        "flag_moderate_underweight": "Underweight / thinness (<-2 SD): Assess nutrition, baseline labs, and arrange close follow-up.",
        "flag_head_circ_abnormal": "Head circumference outside normal limits (<-2 SD or >+2 SD): Consider pediatric/neurology evaluation.",
        # Provenance & Legal dialog
        "prov_title": "Data Sources, Reliability & Legal Notice",
        "prov_body": (
            "1. OFFICIAL PRIMARY DATA SOURCES (Verbatim WHO LMS Tables)\n"
            "• 0–5 Years (0–1826 days): WHO Child Growth Standards (2006)\n"
            "  Repository: github.com/WorldHealthOrganization/anthro (commit: {sha_0_5})\n"
            "  Tables: Length/Height, Weight, BMI, Head Circumference, Weight-for-Length/Height.\n\n"
            "• 5–19 Years (60–228 months): WHO Growth Reference Data (2007)\n"
            "  Repository: github.com/WorldHealthOrganization/anthroplus (commit: {sha_5_19})\n"
            "  Tables: Height (5–19y), Weight (5–10y), BMI (5–19y).\n\n"
            "2. METHODOLOGY & DOUBLE-VERIFICATION\n"
            "• Z-Score (SDS): Official WHO LMS Box-Cox formula with mandatory WHO |Z| > 3 tail adjustment "
            "(SD3/SD23 linear extrapolation) on skewed indicators (Weight, BMI, WFL/WFH).\n"
            "• 24-Month Position Rule: Official WHO ±0.7 cm standardization between recumbent length and standing height.\n"
            "• Genetic Target Height: Tanner formula — Boy: (Mother+Father+13)/2 ± 8.5 cm; Girl: (Mother+Father-13)/2 ± 8.5 cm.\n"
            "• Cross-Check: Verified against 2,084 reference Z-scores across 915 children in WHO's official anthroplus "
            "validation survey with 0.00 SD maximum deviation.\n\n"
            "3. RELIABILITY & CLINICAL NOTE\n"
            "• WHO 0–5y charts are prescriptive international growth standards; 5–19y charts are growth references.\n"
            "• National charts (such as Neyzi 2015 in Turkey) may differ slightly, especially during puberty.\n\n"
            "4. LEGAL DISCLAIMER & COPYRIGHT\n"
            "• This software is strictly for educational, informational, and non-commercial evaluation purposes; it is NOT a medical device (EU MDR / FDA / TİTCK) and must NOT be used for real-world clinical care or patient management.\n"
            "• Provided 'AS IS' and 'AS AVAILABLE' without warranty of any kind, express or implied.\n"
            "• All clinical decisions, diagnoses, treatments, and referrals remain the sole responsibility of a licensed healthcare professional. "
            "The Licensor accepts no liability for any direct or indirect harm or loss arising from use or misuse of this software.\n"
            "• 100% offline — do not enter real patient names, national IDs, or personally identifiable health data.\n"
            "• License: All Rights Reserved — unmodified personal/educational/non-commercial evaluation only; no modification, redistribution, or commercial use without prior written permission.\n\n"
            "Copyright © 2026 Mehmet Said Gözel (@medtoai). All Rights Reserved.\n"
            "GitHub: https://github.com/medtoai/medtoai-growth-toolkit  |  License: Non-Commercial, No-Derivatives (All Rights Reserved)"
        ),
        # First-launch clickwrap consent dialog
        "consent_title": "License Terms & Medical Disclaimer",
        "consent_banner": "NOTICE: This software is NOT a medical device — strictly for educational, informational, and non-commercial evaluation.",
        "consent_body": (
            "Health Micro-Insights — License Terms & Medical Disclaimer\n"
            "Copyright (c) 2026 Mehmet Said Gözel (@medtoai). All Rights Reserved.\n\n"
            "1. MEDICAL DISCLAIMER\n"
            "• This Software is provided strictly for educational, informational, and evaluation purposes.\n"
            "• It is NOT a medical device (not certified or approved under EU MDR, FDA, TİTCK, or any other medical device regulatory framework) "
            "and does NOT provide medical advice, clinical decision support, diagnosis, prognosis, or treatment.\n"
            "• It must NOT be used for real-world clinical care or patient management. All clinical decisions, diagnoses, treatments, "
            "and referrals remain the sole responsibility of a licensed healthcare professional.\n\n"
            "2. LICENSE TERMS (NON-COMMERCIAL, NO-DERIVATIVES)\n"
            "• Permitted strictly to download and run unmodified copies for personal, educational, academic, or non-commercial evaluation.\n"
            "• Without prior written permission from the Licensor, you may NOT modify, create derivative works, redistribute, share, sell, "
            "or use the Software for any direct or indirect commercial, organizational, or clinical/hospital production purpose.\n"
            "• For commercial or institutional licensing, contact the Licensor via GitHub (@medtoai).\n\n"
            "3. NO PERSONAL OR REAL PATIENT DATA\n"
            "• This Software is not intended to process real personal health data. Do NOT enter real patient names, national identification "
            "numbers, or personally identifiable health information into the Software.\n\n"
            "4. DISCLAIMER OF WARRANTY & LIMITATION OF LIABILITY\n"
            "• The Software is provided 'AS IS' and 'AS AVAILABLE' without warranty of any kind. To the fullest extent permitted by law, "
            "the Licensor accepts no liability for any direct or indirect harm, injury, or loss arising from the use or misuse of this Software.\n\n"
            "See the LICENSE file for the complete trilingual license text (EN / TR / FI)."
        ),
        "consent_checkbox": "I have read, understood, and agree to the License Terms, No Real Patient Data rule, and Medical Disclaimer above.",
        "consent_accept": "Accept & Continue",
        "consent_decline": "Decline & Exit",
    },
    "FI": {
        "win_title": "Health Micro-Insights — Kliininen Kasvu- ja Terveysanalyysi (WHO)",
        "header": "Health Micro-Insights",
        "sub": "Vain koulutus- ja tiedotuskäyttöön — ei lääkinnällinen laite; kliininen vastuu on aina lääkärillä.",
        "legal_banner": "Vastuuvapaus: Vain tiedotukseen ja koulutukseen (ei lääkinnällinen laite). Kaikki kliiniset päätökset ovat lääkärin vastuulla.",
        "tab_pediatric": "Lapsen Kasvu (0–19 v)",
        "tab_bmi": "Aikuisten BMI",
        "tab_sleep": "Uniarviointi",
        "tab_water": "Vedentarve",
        "footer": "Vinkki: Voit käyttää pistettä tai pilkkua (70.5 / 70,5). Paina Enter laskeaksesi.",
        "lbl_inputs": "Syötteet",
        "lbl_result": "Tulos",
        "lbl_height": "Pituus (cm):",
        "lbl_weight": "Paino (kg):",
        "lbl_sleep_hours": "Uniaika (tuntia):",
        "btn_calc": "Laske",
        "btn_clear": "Tyhjennä",
        "btn_analyze": "Analysoi",
        "btn_estimate": "Arvioi",
        "btn_copy_ahbs": "Kopioi Yhteenveto",
        "btn_copied": "Kopioitu ✓",
        "btn_sources": "Tietolähteet & Vastuuvapaus",
        "err_title": "Syötevirhe",
        "field_height": "Pituus",
        "field_weight": "Paino",
        "field_sleep": "Uniaika",
        "field_birth_date": "Syntymäaika",
        "field_age_years": "Ikä (Vuotta)",
        "field_age_months": "Ikä (Kuukautta)",
        "field_head_circ": "Päänympärys",
        "field_ga_weeks": "Raskausviikot",
        "field_mother_height": "Äidin pituus",
        "field_father_height": "Isän pituus",
        "field_prev_height": "Aiempi pituus",
        "field_prev_months": "Aikaväli (kk)",
        # Validation errors
        "err_empty": "{field} ei voi olla tyhjä.",
        "err_number": "{field} täytyy olla kelvollinen luku.",
        "err_date_format": "{field} täytyy olla kelvollinen päivämäärä (PP.KK.VVVV tai VVVV-KK-PP).",
        "err_bmi_weight_range": "Painon tulee olla välillä {min}–{max} kg.",
        "err_bmi_height_range": "Pituuden tulee olla välillä {min}–{max} cm.",
        "err_sleep_range": "Uniajan tulee olla välillä {min}–{max} tuntia.",
        "err_water_weight_range": "Painon tulee olla välillä {min}–{max} kg.",
        "err_ped_sex": "Valitse sukupuoli (Poika tai Tyttö).",
        "err_ped_birth_future": "Syntymäaika ei voi olla tulevaisuudessa.",
        "err_ped_age_required": "Syötä syntymäaika tai ikä (vuotta/kuukautta).",
        "err_ped_age_range": "Iän tulee olla välillä 0–19 vuotta (0–228 kk). (Syntymävuoden/päivän syöttämiseen valitse 'Syntymäaika'.)",
        "err_ped_height_range": "Pituuden tulee olla välillä {min}–{max} cm.",
        "err_ped_weight_range": "Painon tulee olla välillä {min}–{max} kg.",
        "err_ped_hc_range": "Päänympäryksen tulee olla välillä {min}–{max} cm.",
        "err_ped_ga_range": "Raskausviikkojen tulee olla välillä {min}–{max}.",
        "err_ped_parent_height": "Vanhemman pituuden tulee olla välillä {min}–{max} cm.",
        "err_ped_both_parents": "Syötä sekä äidin että isän pituus odotuspituuden laskemiseksi.",
        "err_ped_both_prev": "Syötä sekä aiempi pituus että aikaväli (kk) kasvunopeutta varten.",
        "err_ped_prev_interval": "Aikavälin tulee olla > 0 eikä se saa ylittää lapsen ikää.",
        "err_generic": "Syötteen käsittelyssä tapahtui virhe. Tarkista syötetyt arvot.",
        # Adult BMI / Sleep / Water result labels
        "res_bmi": "BMI",
        "res_category": "Luokitus",
        "res_category_who": "Luokitus (WHO Aikuinen)",
        "res_interpretation": "Tulkinta",
        "res_healthy_range": "Terveellinen painoalue (BMI 18.5–24.9)",
        "res_sleep": "Uni",
        "res_hours_unit": "tuntia",
        "res_summary": "Yhteenveto",
        "res_tips": "Vinkit",
        "res_water_need": "Arvioitu päivittäinen vedentarve",
        "res_water_badge": "Päivittäinen Nesteytysarvio",
        "res_placeholder": "Analyysin tulos näkyy tässä.",
        # BMI categories & interpretations
        "cat_underweight": "Alipaino",
        "cat_normal": "Normaali paino",
        "cat_overweight": "Ylipaino",
        "cat_obese_1": "Lihavuus (Luokka I)",
        "cat_obese_2": "Lihavuus (Luokka II)",
        "cat_obese_3": "Vaikea lihavuus (Luokka III)",
        "interp_underweight": "BMI on WHO:n aikuisten terveen alueen (18.5–24.9) alapuolella.",
        "interp_normal": "BMI on WHO:n aikuisten terveellä alueella (18.5–24.9).",
        "interp_overweight": "BMI on WHO:n aikuisten terveen alueen (18.5–24.9) yläpuolella.",
        "interp_obese_1": "BMI viittaa WHO:n luokan I lihavuuteen (30.0–34.9).",
        "interp_obese_2": "BMI viittaa WHO:n luokan II lihavuuteen (35.0–39.9).",
        "interp_obese_3": "BMI viittaa WHO:n luokan III lihavuuteen (40.0 tai yli).",
        # Sleep categories (5 levels)
        "sleep_cat_very_low": "Erittäin vähäinen",
        "sleep_cat_low": "Vähäinen",
        "sleep_cat_recommended": "Suositellulla alueella",
        "sleep_cat_high": "Runsas",
        "sleep_cat_very_high": "Erittäin runsas",
        # Sleep messages
        "sleep_msg_very_low": "Uniaikasi on erittäin lyhyt. Tämä taso liittyy usein heikentyneeseen vireystilaan ja palautumiseen.",
        "sleep_msg_low": "Uniaikasi on alle aikuisille tyypillisesti suositellun alueen (7–9 tuntia). Saatat tuntea väsymystä tai keskittymisvaikeuksia.",
        "sleep_msg_recommended": "Hienoa — tämä on aikuisille yleisesti suositellulla unialueella (7–9 tuntia).",
        "sleep_msg_high": "Uniaikasi on hieman tavallista pidempi. Jos tunnet olosi virkeäksi, se voi olla ok; muuten arvioi unen laatua.",
        "sleep_msg_very_high": "Erittäin pitkä uniaika voi joskus liittyä heikkoon unen laatuun tai muihin tekijöihin. Jos tämä toistuu, asia kannattaa selvittää.",
        # Sleep tips (all 15 distinct tips)
        "sleep_tip_consistent_7days": "Kokeile säännöllistä nukkumaanmeno- ja heräämisaikaa 7 päivän ajan.",
        "sleep_tip_caffeine": "Vältä kofeiinia 6–8 tuntia ennen nukkumaanmenoa.",
        "sleep_tip_screens": "Vähennä kirkkaiden näyttöjen käyttöä 60 minuuttia ennen unta.",
        "sleep_tip_earlier": "Aikaista nukkumaanmenoa 15–30 minuuttia muutaman yön ajan.",
        "sleep_tip_environment": "Pidä makuuhuone viileänä, pimeänä ja hiljaisena.",
        "sleep_tip_meals": "Jos heräilet usein, vältä raskaita aterioita myöhään illalla.",
        "sleep_tip_schedule": "Pidä uniarytmi säännöllisenä myös viikonloppuisin.",
        "sleep_tip_daylight": "Hanki päivänvaloa aamuisin, jos mahdollista.",
        "sleep_tip_tired": "Jos tunnet silti itsesi väsyneeksi, seuraa unen laatua (kuorsaus, heräilyt, stressi).",
        "sleep_tip_quality_check": "Tarkkaile heikon unen laadun merkkejä (usein heräily, kuorsaus).",
        "sleep_tip_stable_wake": "Kokeile tasaista heräämisaikaa ja katso tasoittuuko unen kesto.",
        "sleep_tip_clinician_sleepiness": "Jos päiväväsymys jatkuu, keskustele asiasta terveydenhuollon ammattilaisen kanssa.",
        "sleep_tip_log_1week": "Pidä viikon unipäiväkirjaa (nukkumaanmeno, herääminen, päiväunet).",
        "sleep_tip_lifestyle": "Arvioi elämäntapatekijöitä (stressi, liikkumattomuus, mieliala).",
        "sleep_tip_medical_eval": "Jos tilanne jatkuu väsymyksen kanssa, harkitse lääkärin arviota.",
        # Water
        "water_msg_template": "Arvioitu päivittäinen vedentarve on noin {liters} litraa. Tämä on yleinen ohje ja voi vaihdella aktiivisuuden, ilmaston ja terveyden mukaan.",
        "water_tip_even": "Jaa vedenjuonti tasaisesti pitkin päivää.",
        "water_tip_exercise": "Lisää vedenjuontia liikunnan tai kuuman sään aikana.",
        "water_tip_urine": "Tarkista virtsan väri: vaaleankeltainen kertoo yleensä riittävästä nesteytyksestä.",
        # Pediatric Growth UI labels
        "ped_sec_basic": "Lapsen Mittaukset (Pakolliset)",
        "ped_sec_optional": "Valinnaiset Kliiniset Tiedot (Odotuspituus, Kasvunopeus, Keskosuus)",
        "ped_sec_visual": "WHO Z-piste (SDS) Visuaalinen Jakauma (-3 SD ↔ +3 SD)",
        "ped_lbl_sex": "Sukupuoli:",
        "ped_sex_m": "Poika",
        "ped_sex_f": "Tyttö",
        "ped_lbl_age_mode": "Iän syöttö:",
        "ped_mode_ym": "Ikä (Vuotta + Kk)",
        "ped_mode_dob": "Syntymäaika",
        "ped_lbl_years": "Ikä (Vuotta, 0–19):",
        "ped_lbl_months": "Kuukautta (0–11):",
        "ped_lbl_dob": "Syntymäaika (PP.KK.VVVV):",
        "ped_lbl_height": "Pituus (cm):",
        "ped_lbl_weight": "Paino (kg):",
        "ped_lbl_pos": "Mittausasento:",
        "ped_pos_auto": "Automaattinen (WHO)",
        "ped_pos_lying": "Makuulla",
        "ped_pos_standing": "Seisten",
        "ped_lbl_hc": "Päänympärys (cm, 0–5v):",
        "ped_lbl_ga": "Raskausviikot (<37):",
        "ped_lbl_mother": "Äidin pituus (cm):",
        "ped_lbl_father": "Isän pituus (cm):",
        "ped_lbl_prev_h": "Aiempi pituus (cm):",
        "ped_lbl_prev_m": "Montako kk sitten:",
        # Pediatric indicators & statuses
        "ped_ind_haz": "Ikään suhteutettu pituus",
        "ped_ind_waz": "Ikään suhteutettu paino",
        "ped_ind_baz": "Ikään suhteutettu BMI",
        "ped_ind_whz": "Pituuspaino",
        "ped_ind_hcz": "Päänympärys",
        "ped_stat_normal": "Normaalialueella",
        "ped_stat_haz_short": "Lyhytkasvuisuus (<-2 SD)",
        "ped_stat_haz_severe_short": "Vaikea lyhytkasvuisuus (<-3 SD)",
        "ped_stat_haz_tall": "Pitkäkasvuisuus (>+2 SD)",
        "ped_stat_haz_very_tall": "Huomattavan pitkä (>+2.5 SD)",
        "ped_stat_waz_low": "Alipaino (<-2 SD)",
        "ped_stat_waz_severe_low": "Vaikea alipaino (<-3 SD)",
        "ped_stat_waz_high": "Korkea ikäpaino (>+2 SD)",
        "ped_stat_baz_thin": "Laihuus (<-2 SD)",
        "ped_stat_baz_severe_thin": "Vaikea laihuus (<-3 SD)",
        "ped_stat_baz_risk_overweight": "Ylipainoriski (+1..+2 SD)",
        "ped_stat_baz_overweight": "Ylipaino",
        "ped_stat_baz_obese": "Lihavuus",
        "ped_stat_hcz_micro": "Mikrokefaliaepäily (<-2 SD)",
        "ped_stat_hcz_severe_micro": "Vaikea mikrokefalia (<-3 SD)",
        "ped_stat_hcz_macro": "Makrokefaliaepäily (>+2 SD)",
        "ped_stat_hcz_severe_macro": "Vaikea makrokefalia (>+3 SD)",
        # Pediatric report sections
        "ped_rep_patient": "Potilasyhteenveto",
        "ped_rep_age": "Ikä",
        "ped_rep_corrected_age": "Keskosen korjattu ikä ({ga:.1f} rv)",
        "ped_rep_std_2006": "WHO Child Growth Standards (2006, 0–5 vuotta)",
        "ped_rep_std_2007": "WHO Growth Reference (2007, 5–19 vuotta)",
        "ped_rep_height_adj": "WHO:n 24 kk mittausasennon korjaus tehty ({adj:+.1f} cm → {std:.1f} cm).",
        "ped_rep_waz_note_10y": "Huom: Yli 10-vuotiaille (120 kk) WHO suosittelee BMI-viitearvoa ikäpainon sijaan.",
        "ped_rep_anthro": "WHO Antropometrinen Arvio",
        "ped_rep_target_title": "Geneettinen Odotuspituus (Tanner)",
        "ped_rep_target_line": "Odotuspituus: {target} cm (vaihteluväli: {rmin}–{rmax} cm) | Tavoite-SDS: {tsds:+.2f} | Ero lapsen SDS:ään: {delta:+.2f} SD",
        "ped_rep_target_aligned": "Tulkinta: Lapsen pituus-SDS vastaa vanhempien geneettistä potentiaalia (eron ollessa < 1.5 SD).",
        "ped_rep_target_below": "Tulkinta: Lapsen pituus on selvästi alle vanhempien geneettisen odotuspituuden.",
        "ped_rep_target_above": "Tulkinta: Lapsen pituus on selvästi yli vanhempien geneettisen odotuspituuden.",
        "ped_rep_vel_title": "Kasvunopeus (Vertailu aiempaan mittaukseen)",
        "ped_rep_vel_line": "Vuosikasvu ({months} kk välillä): {vel:.1f} cm/v | Pituus-SDS muutos: {prev_sds:+.2f} → {curr_sds:+.2f} (Δ {delta:+.2f} SD)",
        "ped_rep_vel_expected": "Ikäryhmän odotettu alaraja: ≥ {min_v:.1f} cm/v",
        "ped_rep_vel_short_warn": "Huomio: Alle 3 kk aikaväli voi vääristää vuosikasvua; 6–12 kk väli on luotettavampi.",
        "ped_rep_ref_title": "Lähete- ja Seuranta-arvio",
        "ped_ref_routine": "Rutiiniseuranta riittää",
        "ped_ref_close": "Tihennetty seuranta suositeltavaa (3–6 kk)",
        "ped_ref_refer": "Erikoissairaanhoidon arvio suositeltavaa (Lastentaudit / Endokrinologia)",
        "ped_ref_routine_note": "Mittaukset ovat WHO:n normaalialueella eikä hälytysmerkkejä havaittu.",
        "ped_ref_close_note": "Raja-arvoinen löydös. Suositellaan uusintamittausta 3–6 kk kuluttua.",
        "ped_ref_refer_note": "Harkitse lähetettä erikoissairaanhoitoon seuraavien hälytysmerkkien vuoksi:",
        "ped_rep_source_footer": "Lähde: {standard} (Viralliset WHO LMS-taulukot). Kliinisen päätöksenteon tuki.",
        # Red flag descriptions
        "flag_implausible_measurement": "Poikkeuksellinen mittausarvo (WHO-tarkistuslippu) — tarkista syötetyt arvot!",
        "flag_short_stature": "Pituus-SDS < -2.0: Lyhytkasvuisuuskriteeri täyttyy — harkitse lastenlääkärin/endokrinologin arviota.",
        "flag_borderline_short": "Pituus-SDS välillä -2.0…-1.5: Seuraa kasvunopeutta tiheästi 3–6 kk välein.",
        "flag_extreme_tall": "Huomattava pitkäkasvuisuus (> +2.5 SD tai > 1.5 SD yli odotuspituuden).",
        "flag_target_gap_severe": "Pituus-SDS on > 2.0 SD alle geneettisen odotuspituuden.",
        "flag_target_gap_moderate": "Pituus-SDS on 1.5–2.0 SD alle geneettisen odotuspituuden: Tihennetty seuranta.",
        "flag_low_velocity": "Vuosittainen pituuskasvu jää alle ikäryhmän odotetun alarajan.",
        "flag_height_sds_drop": "Pituus-SDS laskenut ≥ 0.5 SD (kasvukanavan lasku): Tärkeä hälytysmerkki.",
        "flag_short_interval_velocity": "Mittausväli < 3 kk; tarkista kasvunopeus ≥ 6 kk välillä.",
        "flag_short_and_obese": "Lyhytkasvuisuus + lihavuus yhdessä: Ensisijainen endokrinologisen selvittelyn aihe.",
        "flag_obesity": "BMI lihavuusalueella: Suositellaan aineenvaihdunnan ja elintapojen arviota.",
        "flag_overweight": "BMI ylipainoalueella: Ravitsemus- ja liikuntaohjaus sekä seuranta.",
        "flag_severe_underweight": "Vaikea alipaino / laihuus (<-3 SD): Kiireellinen pediatrinen arvio.",
        "flag_moderate_underweight": "Alipaino / laihuus (<-2 SD): Ravitsemusarvio ja tihennetty seuranta.",
        "flag_head_circ_abnormal": "Päänympärys poikkeaa normaalista (<-2 SD tai >+2 SD): Harkitse jatkoarviota.",
        # Provenance & Legal dialog
        "prov_title": "Tietolähteet, Luotettavuus & Vastuuvapaus",
        "prov_body": (
            "1. VIRALLISET WHO-TIETOLÄHTEET (Suoraan WHO:n LMS-taulukoista)\n"
            "• 0–5 vuotta (0–1826 pv): WHO Child Growth Standards (2006)\n"
            "  Lähde: github.com/WorldHealthOrganization/anthro (commit: {sha_0_5})\n"
            "• 5–19 vuotta (60–228 kk): WHO Growth Reference Data (2007)\n"
            "  Lähde: github.com/WorldHealthOrganization/anthroplus (commit: {sha_5_19})\n\n"
            "2. MENETELMÄ & VARMENNUS\n"
            "• Virallinen WHO LMS Box-Cox Z-pistelaskenta ja |Z| > 3 häntäkorjaus.\n"
            "• 24 kk mittausasennon ±0.7 cm WHO-standardointi.\n"
            "• Geneettinen odotuspituus: Tannerin kaava (±8.5 cm).\n"
            "• Ristiintarkistus: 2 084 virallista WHO-vertailuarvoa (915 lasta), suurin poikkeama 0.00 SD.\n\n"
            "3. VASTUUVAPAUSLAUSEKE & TEKIJÄNOIKEUS\n"
            "• Ohjelmisto on tarkoitettu vain koulutus-, tiedotus- ja ei-kaupalliseen arviointikäyttöön; se EI ole lääkinnällinen laite (EU MDR / FDA / TİTCK) eikä sitä saa käyttää todellisessa kliinisessä hoidossa.\n"
            "• Tarjotaan 'sellaisenaan' (AS IS) ilman takuuta. Kaikki kliiniset päätökset, diagnoosit, hoidot ja lähetteet ovat yksinomaan laillistetun terveydenhuollon ammattihenkilön vastuulla.\n"
            "• 100 % offline — älä syötä todellisten potilaiden nimiä, henkilötunnuksia tai tunnistettavia terveystietoja.\n"
            "• Lisenssi: Kaikki oikeudet pidätetään — vain muuttamattoman kopion henkilökohtaiseen/koulutukselliseen/ei-kaupalliseen arviointiin; muokkaus, uudelleenjakelu ja kaupallinen käyttö kielletty ilman kirjallista lupaa.\n\n"
            "Tekijänoikeus © 2026 Mehmet Said Gözel (@medtoai). Kaikki oikeudet pidätetään.\n"
            "GitHub: https://github.com/medtoai/medtoai-growth-toolkit  |  Lisenssi: Ei-kaupallinen, muuttamaton (All Rights Reserved)"
        ),
        # First-launch clickwrap consent dialog
        "consent_title": "Lisenssiehdot ja lääketieteellinen vastuuvapauslauseke",
        "consent_banner": "HUOMIO: Tämä ohjelmisto EI ole lääkinnällinen laite — vain koulutus-, tiedotus- ja ei-kaupalliseen arviointikäyttöön.",
        "consent_body": (
            "Health Micro-Insights — Lisenssiehdot ja lääketieteellinen vastuuvapauslauseke\n"
            "Tekijänoikeus (c) 2026 Mehmet Said Gözel (@medtoai). Kaikki oikeudet pidätetään.\n\n"
            "1. LÄÄKETIETEELLINEN VASTUUVAPAUSLAUSEKE\n"
            "• Tämä Ohjelmisto tarjotaan yksinomaan koulutus-, tiedotus- ja arviointitarkoituksiin.\n"
            "• Se EI ole lääkinnällinen laite (ei sertifioitu tai hyväksytty EU:n MDR-asetuksen, FDA:n, TİTCK:n tai minkään muun "
            "sääntelykehyksen mukaisesti) eikä tarjoa lääketieteellistä neuvontaa, kliinistä päätöksenteon tukea, diagnoosia, ennustetta tai hoitoa.\n"
            "• Sitä EI SAA käyttää todellisessa kliinisessä hoidossa tai potilaan hoidon hallinnassa. Kaikki kliiniset päätökset, diagnoosit, "
            "hoidot ja lähetteet ovat yksinomaan laillistetun terveydenhuollon ammattihenkilön vastuulla.\n\n"
            "2. LISENSSIEHDOT (EI-KAUPALLINEN, MUUTTAMATON)\n"
            "• Sallittu yksinomaan muuttamattomien kopioiden lataamiseen ja suorittamiseen henkilökohtaiseen, koulutukselliseen, "
            "akateemiseen tai ei-kaupalliseen arviointikäyttöön.\n"
            "• Ilman Lisenssinantajan etukäteen antamaa kirjallista lupaa Ohjelmistoa EI SAA muokata, luoda johdannaisteoksia, "
            "jakaa edelleen, myydä tai käyttää kaupalliseen, organisaation tai kliinisen/sairaalaympäristön tuotantokäyttöön.\n"
            "• Kaupallisissa tai institutionaalisissa lisenssiasioissa ota yhteyttä GitHubin kautta (@medtoai).\n\n"
            "3. HENKILÖ- JA TODELLISTEN POTILASTIETOJEN KIELTO\n"
            "• Tätä Ohjelmistoa ei ole tarkoitettu todellisten henkilökohtaisten terveystietojen käsittelyyn. ÄLÄ syötä Ohjelmistoon "
            "todellisten potilaiden nimiä, henkilötunnuksia tai tunnistettavia terveystietoja.\n\n"
            "4. TAKUUN VASTUUVAPAUS JA VASTUUNRAJOITUS\n"
            "• Ohjelmisto tarjotaan 'SELLAISENAAN' (AS IS) ilman minkäänlaista takuuta. Lain sallimassa enimmäislaajuudessa Lisenssinantaja "
            "ei vastaa mistään suorasta tai epäsuorasta haitasta, vammasta tai menetyksestä, joka johtuu Ohjelmiston käytöstä tai väärinkäytöstä.\n\n"
            "Katso täydellinen kolmikielinen lisenssiteksti (EN / TR / FI) LICENSE-tiedostosta."
        ),
        "consent_checkbox": "Olen lukenut ja ymmärtänyt yllä olevat lisenssiehdot, potilastietokiellon ja lääketieteellisen vastuuvapauslausekkeen sekä hyväksyn ne.",
        "consent_accept": "Hyväksy ja jatka",
        "consent_decline": "Hylkää ja sulje",
    },
}


def get_bundle(lang: str) -> dict[str, str]:
    """Return translation dictionary for the selected language."""
    return TRANSLATIONS.get(lang, TRANSLATIONS[DEFAULT_LANGUAGE])


def tr(lang: str, key: str, **kwargs: Any) -> str:
    """Translate a key into the selected language with optional formatting."""
    bundle = get_bundle(lang)
    template = bundle.get(key) or TRANSLATIONS["EN"].get(key, key)
    return template.format(**kwargs) if kwargs else template


def parse_float(value: str, field_key: str, lang: str = DEFAULT_LANGUAGE) -> float:
    """Parse a localized decimal string (supports dot or comma) or raise ValidationError."""
    cleaned = value.strip().replace(",", ".")
    if not cleaned:
        raise ValidationError(
            "err_empty",
            f"{tr('EN', field_key)} cannot be empty.",
            field_key=field_key,
        )
    try:
        return float(cleaned)
    except ValueError as exc:
        raise ValidationError(
            "err_number",
            f"{tr('EN', field_key)} must be a valid number.",
            field_key=field_key,
        ) from exc


def parse_optional_float(
    value: str,
    field_key: str,
    lang: str = DEFAULT_LANGUAGE,
) -> float | None:
    """Return None when blank; otherwise parse localized float or raise ValidationError."""
    if not value.strip():
        return None
    return parse_float(value, field_key, lang)


def parse_date_flexible(
    value: str,
    field_key: str,
    lang: str = DEFAULT_LANGUAGE,
) -> date:
    """Parse DD.MM.YYYY, DD/MM/YYYY, or YYYY-MM-DD."""
    cleaned = value.strip()
    if not cleaned:
        raise ValidationError(
            "err_empty",
            f"{tr('EN', field_key)} cannot be empty.",
            field_key=field_key,
        )
    for fmt in ("%d.%m.%Y", "%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(cleaned, fmt).date()
        except ValueError:
            continue
    raise ValidationError(
        "err_date_format",
        f"{tr('EN', field_key)} must be a valid date.",
        field_key=field_key,
    )


def format_error(error: Exception, lang: str = DEFAULT_LANGUAGE) -> str:
    """Return a clear, localized error message for ValidationError or generic exceptions."""
    if isinstance(error, ValidationError):
        params = dict(error.params)
        if "field_key" in params:
            field_key = str(params.pop("field_key"))
            params["field"] = tr(lang, field_key)
        return tr(lang, error.error_key, **params)
    return tr(lang, "err_generic")


def format_bmi_result(result: BMIResult, lang: str = DEFAULT_LANGUAGE) -> dict[str, str]:
    """Format BMIResult into localized badge text, severity, and display body."""
    category = tr(lang, result.category_key)
    interpretation = tr(lang, result.interpretation_key)
    body = (
        f"{tr(lang, 'res_bmi')}: {result.bmi}\n"
        f"{tr(lang, 'res_category_who')}: {category}\n"
        f"{tr(lang, 'res_interpretation')}: {interpretation}\n\n"
        f"{tr(lang, 'res_healthy_range')}: "
        f"{result.healthy_weight_min}–{result.healthy_weight_max} kg"
    )
    return {
        "badge": f"{result.bmi} • {category}",
        "severity": result.severity,
        "body": body,
    }


def format_sleep_result(insight: SleepInsight, lang: str = DEFAULT_LANGUAGE) -> dict[str, str]:
    """Format SleepInsight into localized badge text, severity, and display body."""
    category = tr(lang, insight.category_key)
    summary = tr(lang, insight.message_key)
    tips_lines = "\n".join(f"• {tr(lang, key)}" for key in insight.tip_keys)
    body = (
        f"{tr(lang, 'res_sleep')}: {insight.hours:.1f} {tr(lang, 'res_hours_unit')}\n"
        f"{tr(lang, 'res_category')}: {category}\n\n"
        f"{tr(lang, 'res_summary')}:\n{summary}\n\n"
        f"{tr(lang, 'res_tips')}:\n{tips_lines}"
    )
    return {
        "badge": f"{insight.hours:.1f} {tr(lang, 'res_hours_unit')} • {category}",
        "severity": insight.severity,
        "body": body,
    }


def format_water_result(insight: WaterInsight, lang: str = DEFAULT_LANGUAGE) -> dict[str, str]:
    """Format WaterInsight into localized badge text, severity, and display body."""
    summary = tr(lang, "water_msg_template", liters=insight.liters)
    tips_lines = "\n".join(f"• {tr(lang, key)}" for key in insight.tip_keys)
    body = (
        f"{tr(lang, 'field_weight')}: {insight.weight_kg:.1f} kg\n"
        f"{tr(lang, 'res_water_need')}: {insight.liters} L\n\n"
        f"{tr(lang, 'res_summary')}:\n{summary}\n\n"
        f"{tr(lang, 'res_tips')}:\n{tips_lines}"
    )
    return {
        "badge": f"{insight.liters} L • {tr(lang, 'res_water_badge')}",
        "severity": insight.severity,
        "body": body,
    }


def _fmt_percentile(p: float) -> str:
    if p < 0.1:
        return "<0.1"
    if p > 99.9:
        return ">99.9"
    return f"{p:.1f}"


def _fmt_age_human(age_months: float, lang: str) -> str:
    total_m = int(round(age_months))
    years, months = divmod(total_m, 12)
    if lang == "TR":
        if years == 0:
            return f"{age_months:.1f} ay"
        return f"{years} yıl {months} ay ({age_months:.1f} ay)"
    if lang == "FI":
        if years == 0:
            return f"{age_months:.1f} kk"
        return f"{years} v {months} kk ({age_months:.1f} kk)"
    if years == 0:
        return f"{age_months:.1f} mo"
    return f"{years}y {months}m ({age_months:.1f} mo)"


def format_pediatric_result(
    result: PediatricGrowthResult,
    lang: str = DEFAULT_LANGUAGE,
) -> dict[str, Any]:
    """Format PediatricGrowthResult for GUI report, Z-score chart, and AHBS clipboard."""
    sex_label = tr(lang, "ped_sex_m" if result.sex == "M" else "ped_sex_f")
    std_label = tr(
        lang,
        "ped_rep_std_2006" if result.standard_key == "who_2006" else "ped_rep_std_2007",
    )

    ref_badge_key = {
        "routine": "ped_ref_routine",
        "close_followup": "ped_ref_close",
        "refer": "ped_ref_refer",
    }[result.referral_level]
    badge = tr(lang, ref_badge_key)

    indicator_list: list[IndicatorResult] = [
        ind
        for ind in (
            result.height_for_age,
            result.weight_for_age,
            result.bmi_for_age,
            result.weight_for_lenhei,
            result.head_circ_for_age,
        )
        if ind is not None
    ]

    chart_items = []
    anthro_lines = []
    for ind in indicator_list:
        ind_label = tr(lang, f"ped_ind_{ind.indicator_key}")
        stat_label = tr(lang, ind.status_key)
        p_str = _fmt_percentile(ind.percentile)
        val_str = f"{ind.value} {ind.unit}"
        flag_mark = " [!]" if ind.flagged_implausible else ""
        anthro_lines.append(
            f"• {ind_label}: {val_str}  →  {ind.zscore:+.2f} SDS ({p_str}.p) — {stat_label}{flag_mark}"
        )
        chart_items.append(
            {
                "label": ind_label,
                "value_str": val_str,
                "zscore": ind.zscore,
                "percentile_str": f"{p_str}.p",
                "status": stat_label,
                "severity": ind.severity,
                "flagged": ind.flagged_implausible,
            }
        )

    sections: list[str] = []

    # 1. Patient header
    age_str = _fmt_age_human(result.chronological_age_months, lang)
    header_lines = [
        f"{tr(lang, 'ped_rep_patient')}: {sex_label} | {tr(lang, 'ped_rep_age')}: {age_str}",
    ]
    if result.corrected_for_prematurity and result.gestational_weeks is not None:
        corr_str = _fmt_age_human(result.effective_age_months, lang)
        header_lines.append(
            f"  ↳ {tr(lang, 'ped_rep_corrected_age', ga=result.gestational_weeks)}: {corr_str}"
        )
    if abs(result.height_adjustment_cm) > 1e-6:
        header_lines.append(
            f"  ↳ {tr(lang, 'ped_rep_height_adj', adj=result.height_adjustment_cm, std=result.standardized_height_cm)}"
        )
    sections.append("\n".join(header_lines))

    # 2. Anthropometric table
    anthro_block = f"{tr(lang, 'ped_rep_anthro')}:\n" + "\n".join(anthro_lines)
    if result.weight_for_age is None:
        anthro_block += f"\n  ({tr(lang, 'ped_rep_waz_note_10y')})"
    sections.append(anthro_block)

    # 3. Genetic Target Height
    if result.target_height is not None:
        th = result.target_height
        if th.delta_from_target_sds < -1.5:
            interp_key = "ped_rep_target_below"
        elif th.delta_from_target_sds > 1.5:
            interp_key = "ped_rep_target_above"
        else:
            interp_key = "ped_rep_target_aligned"
        target_block = (
            f"{tr(lang, 'ped_rep_target_title')}:\n"
            f"• {tr(lang, 'ped_rep_target_line', target=th.target_cm, rmin=th.range_min_cm, rmax=th.range_max_cm, tsds=th.target_sds, delta=th.delta_from_target_sds)}\n"
            f"• {tr(lang, interp_key)}"
        )
        sections.append(target_block)

    # 4. Growth Velocity
    if result.growth_velocity is not None:
        gv = result.growth_velocity
        vel_lines = [
            f"{tr(lang, 'ped_rep_vel_title')}:",
            "• "
            + tr(
                lang,
                "ped_rep_vel_line",
                months=gv.interval_months,
                vel=gv.cm_per_year,
                prev_sds=gv.prev_height_zscore or 0.0,
                curr_sds=result.height_for_age.zscore,
                delta=gv.delta_height_sds or 0.0,
            ),
        ]
        if gv.min_expected_cm_per_year is not None:
            vel_lines.append(
                f"• {tr(lang, 'ped_rep_vel_expected', min_v=gv.min_expected_cm_per_year)}"
            )
        if gv.short_interval_warning:
            vel_lines.append(f"• {tr(lang, 'ped_rep_vel_short_warn')}")
        sections.append("\n".join(vel_lines))

    # 5. Clinical Referral & Red Flags
    ref_lines = [f"{tr(lang, 'ped_rep_ref_title')}: {badge}"]
    if result.referral_level == "routine":
        ref_lines.append(f"• {tr(lang, 'ped_ref_routine_note')}")
    elif result.referral_level == "close_followup":
        ref_lines.append(f"• {tr(lang, 'ped_ref_close_note')}")
        for fk in result.flag_keys:
            ref_lines.append(f"  - {tr(lang, fk)}")
    else:
        ref_lines.append(f"• {tr(lang, 'ped_ref_refer_note')}")
        for fk in result.flag_keys:
            ref_lines.append(f"  - {tr(lang, fk)}")
    sections.append("\n".join(ref_lines))

    # 6. Source citation footer
    sections.append(tr(lang, "ped_rep_source_footer", standard=std_label))

    # Compact AHBS copyable summary
    haz = result.height_for_age
    baz = result.bmi_for_age
    ahbs_parts = [
        f"{sex_label}, {age_str}",
        f"{tr(lang, 'field_height')}: {haz.value} cm ({haz.zscore:+.2f} SDS, {_fmt_percentile(haz.percentile)}.p)",
    ]
    if result.weight_for_age is not None:
        waz = result.weight_for_age
        ahbs_parts.append(
            f"{tr(lang, 'field_weight')}: {waz.value} kg ({waz.zscore:+.2f} SDS, {_fmt_percentile(waz.percentile)}.p)"
        )
    else:
        ahbs_parts.append(f"{tr(lang, 'field_weight')}: {result.weight_kg} kg")
    ahbs_parts.append(
        f"{tr(lang, 'res_bmi')}: {baz.value} ({baz.zscore:+.2f} SDS, {_fmt_percentile(baz.percentile)}.p)"
    )
    if result.head_circ_for_age is not None:
        hcz = result.head_circ_for_age
        ahbs_parts.append(
            f"{tr(lang, 'field_head_circ')}: {hcz.value} cm ({hcz.zscore:+.2f} SDS, {_fmt_percentile(hcz.percentile)}.p)"
        )
    if result.target_height is not None:
        th = result.target_height
        ahbs_parts.append(
            f"Hedef Boy: {th.target_cm} cm ({th.target_sds:+.2f} SDS, Δ{th.delta_from_target_sds:+.2f})"
            if lang == "TR"
            else f"Target Ht: {th.target_cm} cm ({th.target_sds:+.2f} SDS, Δ{th.delta_from_target_sds:+.2f})"
        )
    if result.growth_velocity is not None:
        gv = result.growth_velocity
        ahbs_parts.append(f"Hız: {gv.cm_per_year:.1f} cm/yıl" if lang == "TR" else f"Vel: {gv.cm_per_year:.1f} cm/yr")
    ahbs_parts.append(f"[{badge} | {std_label}]")
    ahbs_note = " | ".join(ahbs_parts)

    return {
        "badge": badge,
        "severity": result.referral_severity,
        "chart_items": chart_items,
        "body": "\n\n".join(sections),
        "ahbs_note": ahbs_note,
    }


def format_data_provenance_text(lang: str = DEFAULT_LANGUAGE) -> str:
    """Return full provenance, commit SHAs, formula details, and reliability notice."""
    meta = get_who_data_metadata()
    sha_0_5 = meta["who_2006"]["commit_sha"][:10]
    sha_5_19 = meta["who_2007"]["commit_sha"][:10]
    return tr(lang, "prov_body", sha_0_5=sha_0_5, sha_5_19=sha_5_19)
