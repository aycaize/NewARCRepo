# ARC-AGI-3 Agent — Deney Günlüğü

Bu dosya bütün agent deneylerinin kısa ve kronolojik özetidir. Yerel skorlar
25 oyunluk suite'ten gelir; Kaggle hidden evaluation ile doğrudan kıyaslanamaz.

## 2026-08-11 — İlk baseline'lar

### v1 — Count-based exploration

- Exact state ile least-tried seçim ve dead-action filtresi eklendi.
- Yerel: `0.0`. Ayrı submit edilmeden v2 ile değiştirildi.

### v2 — Hiyerarşik aksiyon seçimi

- Önce 7 action type, sonra gerekirse ACTION6 bucket seçilerek click bias'ı
  giderildi.
- Kaggle public: **0.11**.

### v3 — Reward tracking ve explore/exploit

- Level reward, death penalty ve decay'li credit assignment; `%30` exploit ve
  `%70` least-tried exploration eklendi.
- Yerel ilk suite: `0.0544`; 3-run baseline ortalaması yaklaşık `0.090`.
- Kaggle public: **0.25**. Doğrulanmış en iyi baseline oldu.

## 2026-08-12 — Erken v3 deneyleri

### v4 — Güçlü death penalty / 400-action denemesi

- `DEATH_PENALTY -0.5 -> -1.5`; 400 action verimsiz bulunup 200'e dönüldü.
- Yerel 3-run ortalaması yaklaşık `0.063`; Kaggle public: **0.13**.
- Karar: Penalty `-0.5`, policy v3'e döndürüldü.

### v5 — Exploit 0.3 -> 0.4

- Yerel 3-run ortalaması yaklaşık `0.070`.
- Karar: Reddedildi, submit edilmedi.

### v6 — Credit decay 0.85 -> 0.95

- Daha uzun reward yayılımı denendi; yerel ortalama yaklaşık `0.0035`.
- Karar: Reddedildi.

### v7 — available_actions filtresi

- Legal olmayan action type'lar elendi.
- Yerel ortalama yaklaşık `0.172`; Kaggle public: **0.01**.
- Karar: Hidden-set regresyonu; v3'e dönüş.

### v8 — Coarse policy fingerprint

- Exact yerine downsampled state eşleştirmesi denendi.
- Yerel ortalama yaklaşık `0.063`; net kazanç yok.
- Karar: v3'e dönüş.

## 2026-08-13 — Öğrenilmiş görsel temsil

### v9 — CNN action-type estimator

- Stage-1 type değerleri yaklaşık 90K parametreli online CNN'den üretildi;
  ACTION6 bucket policy tabular kaldı.
- Yerel: `0.086, 0.235, 0.026`; ortalama `~0.116`.
- Kaggle public: **0.02**. Karar: Reddedildi, v3'e dönüş.

### Yerel/Kaggle validation incelemesi

- Yerel 25 oyunun hidden evaluation'ı temsil etmediği sonucuna varıldı.
- Yerel testler skor tahmini yerine sanity/regression kontrolü olarak
  kullanılmaya başlandı.

## 2026-08-15 — Kontrollü v3.x deneyleri

### v3.1 — Level-local reward trace

- Level-up sonrası trace temizlendi.
- Yerel 3-run ortalaması: **0.054741**. Reddedildi.

### v3.2 — Level-aware learning keys

- Visit/value/dead-action anahtarlarına level eklendi.
- Yerel 3-run ortalaması: **0.011364**. Fazla sparsity; reddedildi.

### v3.3 — Action-effect tie-breaker

- Eşit type adaylarında görünür frame değişikliği oranı tercih edildi.
- Yerel 3-run ortalaması: **0.007055**. Reddedildi.

### v3.4 — ACTION6 grid 8x8 -> 4x4

- Click alanı 64 bucket'tan 16'ya indirildi.
- Yerel 3-run ortalaması: **0.074192**. v3'ü geçmedi; 8x8 geri geldi.

### v3.5 — Global ACTION6 coverage

- Eşit bucket'larda oyun genelinde en az kullanılan bölge tercih edildi.
- Yerel 3-run ortalaması: **0.025388**. Reddedildi.

### v3.6 — State-delta telemetry

- Policy değişmeden frame değişim miktarı loglandı.
- Yerel 3-run ortalaması: **0.025216**. Diagnostik olarak kullanıldı.

### v3.7 — Geçiş deneyi

- Ayrı changelog kaydı yok; üç mevcut log da `0.0` gösteriyor.
- Karar: Reddedildi.

### v3.8 — Reset novelty

- Failed life'ta az kullanılan type, sonraki yaşamın ilk 15 aksiyonundaki
  tie-break'lerde tercih edildi.
- Deterministik 10-seed ortalaması: **0.031165**.
- Bazı zero seed'ler kurtuldu, güçlü seed'ler bozuldu.

### v3.9 — Delayed reset novelty

- Novelty, 2 failed life sonrası yalnızca ilk 5 non-RESET aksiyonda çalıştı.
- Deterministik 10-seed ortalaması: **0.057610**; 8/10 non-zero.
- Reset novelty varyantları içinde en dengeli policy seçildi.

### v3.10 — Conservative delayed novelty

- Aktivasyon 3 failed life ve ilk 3 aksiyona daraltıldı.
- Deterministik 10-seed ortalaması: **0.053335**. v3.9'u geçmedi.

### v3.11 — Stagnation-triggered novelty

- Son iki failed-life type dağılımına cosine similarity `>= 0.82` şartı
  eklendi.
- Deterministik 10-seed ortalaması: **0.047180**. v3.9'u geçmedi.

## 2026-08-16 — Telemetry ve son submission

### v3.12 — Exact diversity telemetry

- v3.9 değişmeden life başına exact unique-state diversity loglandı.
- Deterministik 10-seed ortalaması: **0.057610**, v3.9 ile aynı.
- Exact diversity'nin özellikle `sp80` yaşamlarında doygun olduğu görüldü.

### v3.13 — Coarse structural telemetry

- Exact policy fingerprint korundu; telemetry için dominant renklerden immutable
  8x8 structural fingerprint üretildi.
- Deterministik 10-seed ortalaması: **0.057610**, v3.9 ile aynı.
- `sp80`: başarılı yaşam coarse ortalaması `0.341259`, failed life ortalaması
  `0.166449`; exact diversity iki grupta da `1.0`.
- Submission: `TEST_SEED = 1010`; Kaggle public: **0.06**.
- Karar: Coarse diversity sinyal veriyor; henüz policy/threshold'a bağlanmadı.

### v3.14 — Coarse structural effect tie-breaker

- v3.9'un exploit ve least-tried kuralları korunarak yalnızca eşit action-type
  adaylarında coarse değişim üretme oranı tercih edilmeye başlandı.
- İki gözlemden az type'lar nötr `0.5` kabul ediliyor; GAME_OVER geçişleri
  effect hesabına katılmıyor; ACTION6 iç bucket policy değişmedi.
- Deterministik 10-seed ortalaması: **0.004185**; medyan `0`; non-zero
  seed `1/10`. Yalnız seed 1009, `m0r0` level 1 ile `0.041853` aldı.
- v3.9 referansı `0.057610` ve `8/10` non-zero iken güçlü seed'lerin tamamı
  çöktü.
- Karar: Kesin biçimde reddedildi; submit edilmedi ve v3.13/v3.9'a dönüldü.

### v10 — Object-centric ACTION6 targets

- Stage-1 v3.9 policy korunarak ACTION6'nın sabit 8x8 hedefleri, dominant arka
  plan dışındaki aynı-renk connected component merkezleriyle değiştirildi.
- Merkez, component içindeki centroid'e en yakın gerçek pixel olarak seçiliyor;
  component bulunamazsa mevcut 8x8 grid fallback kullanılıyor.
- Deterministik 10-seed ortalaması: **0.083151**; medyan `0.079469`;
  non-zero seed `10/10`. v3.9 referansı `0.057610`, medyan `0.019197` ve
  `8/10` non-zero idi.
- Altı farklı oyun level geçti: `cd82`, `lp85`, `m0r0`, `r11l`, `sp80`,
  `vc33`. Güçlü 1002/1005/1006 seed'leri korunurken 1003 geriledi.
- Submission seed modu: random (`TEST_SEED = None`).
- Kaggle public: **0.20**; v3.13'ün `0.06` skoruna göre yaklaşık 3.3 kat
  artış, fakat v3'ün doğrulanmış `0.25` rekorunun altında.
- Karar: Object-centric ACTION6 hidden sette güçlü biçimde genellendi ve yeni
  mimari yön olarak kabul edildi; sonraki deneyler v10 üzerinden ilerleyecek.

### v11 — Multi-color object components

- v10'daki same-color connected component koşulu, dominant arka plan dışındaki
  bütün bitişik renkleri tek foreground nesnesinde birleştirecek şekilde
  değiştirildi; diğer policy davranışları aynı kaldı.
- Bilinen risk: Bitişik fakat anlamsal olarak ayrı nesneler yanlışlıkla tek
  component olabilir; oyun bazlı regresyonda ilk kontrol edilecek hipotez bu.
- Deterministik 10-seed ortalaması: **0.050750**; medyan `0.025050`;
  non-zero `7/10`. v10 referansı `0.083151`, `0.079469`, `10/10` idi.
- Oyun kapsamı 6'dan 3'e (`r11l`, `sp80`, `tr87`) düştü; 1002/1005
  tamamen çökerken 1007–1009 iyileşti ve yeni `tr87` sinyali oluştu.
- Karar: Yanlış foreground birleşmesi güçlü seed ve oyun kapsamını bozdu;
  reddedildi, submit edilmedi ve v10'a dönüldü.
- Kaggle public: uygulanmadı.

### v12 — Bounding-box-center targets

- v10'un same-color 4-connected component çıkarımı korundu; yalnız ACTION6
  hedefi centroid'e en yakın gerçek component pixelinden component bounding-box
  merkezine taşındı.
- Amaç, hollow/outline düğme ve nesnelerde kenar yerine mantıksal iç merkeze
  tıklamak; diğer policy davranışları değişmedi.
- Deterministik 10-seed ortalaması: **0.065110**; medyan `0.039252`;
  non-zero `9/10`. v10 referansı `0.083151`, `0.079469`, `10/10` idi.
- 1005/1008 iyileşti ve `tr87` geldi; 1001/1004/1007 ciddi geriledi,
  1009 sıfırlandı ve `cd82` kapsamdan çıktı.
- Karar: Bbox merkezi bazı hollow hedeflere yardım etse de genel dayanıklılığı
  düşürdü; reddedildi, submit edilmedi ve v10'a dönüldü.
- Kaggle public: uygulanmadı.

### v13 — Hollow-aware object targets

- v10 same-color component çıkarımı korundu. Component maskesinin bounding-box
  sınırından flood-fill ile ulaşılamayan en büyük kapalı iç bölgesi varsa onun
  merkezine; yoksa v10'un gerçek component-pixel centroid hedefine tıklanıyor.
- Amaç v12'nin hollow hedef kazancını seçici kullanırken solid/açık şekillerde
  v10 davranışını aynen korumak.
- Deterministik 10-seed ortalaması: **0.070686**; medyan `0.046714`;
  non-zero `9/10`, oyun kapsamı 4. v10 referansı `0.083151`, `0.079469`,
  `10/10` ve 6 oyun idi.
- 1003/1006/1009 iyileşti; 1001 sıfırlandı, 1004 geriledi ve `cd82/lp85`
  kapsamdan çıktı.
- Karar: Hollow hedefleme bazı durumlara yardım etse de genel dayanıklılığı
  azalttı; reddedildi, submit edilmedi ve v10'a dönüldü.
- Kaggle public: uygulanmadı.

### v14 — Tracked object coverage

- v10 same-color component ve gerçek-pixel centroid hedefleri korundu.
- Ardışık ACTION6 gözlemlerindeki aynı renkli, pixel overlap'ı olan component'ler
  kalıcı track kimliğiyle eşleştirildi; exact value/visit kriterinde eşit kalan
  hedeflerde daha az tıklanmış object track tercih edildi.
- Track eşleşmesi overlap yoksa yeni kimlik oluşturuyor; 8x8 fallback ve Stage-1
  v3.9 policy değişmedi.
- Deterministik 10-seed ortalaması: **0.036253**; medyan `0.010516`;
  non-zero `8/10`, oyun kapsamı 5. v10 referansı `0.083151`, `0.079469`,
  `10/10` ve 6 oyun idi.
- Yeni `tn36/tr87` sinyali çıktı; 1002/1004/1005/1007 çöktü ve v10'un
  `cd82/lp85/vc33` kapsamı kayboldu.
- Karar: Object-level coverage de yararlı tekrarları fazla bastırdı;
  reddedildi, submit edilmedi ve v10'a dönüldü.
- Kaggle public: uygulanmadı.

### v15 — Simple-action object-motion telemetry

- v10 policy değiştirilmeden simple action öncesi/sonrası same-color component'ler
  renk ve normalize shape ile eşleştiriliyor; yer değiştiren nesnelerin `(dx,dy)`
  vektörleri `[MOTION]` satırlarında loglanıyor.
- Motion verisi action selection'a girmiyor ve RNG tüketmiyor; amaç directional
  action semantics için önce gözlemsel kanıt toplamak.
- Deterministik 1001–1010 skorları v10 ile seed bazında birebir eşleşti;
  ortalama **0.083151**. Toplam 41.634 `[MOTION]` kaydı toplandı.
- Genel hareket oranları: ACTION1 `%39.2`, ACTION2 `%41.7`, ACTION3 `%41.2`,
  ACTION4 `%48.1`; ACTION5 `%10.1`, ACTION7 `%9.4`.
- Birçok oyunda dominant semantics `%90–100` tutarlıydı: ACTION1 yukarı,
  ACTION2 aşağı, ACTION3 sola, ACTION4 sağa. `sp80`, `dc22`, `cn04` gibi
  oyunlarda dört yönün tamamı net biçimde doğrulandı.
- Karar: Directional action planning için güçlü gözlemsel kanıt elde edildi;
  pahalı telemetry submit kodundan çıkarılıp v10'a dönüldü.
- Kaggle public: telemetry-only, planlanmıyor.

### v16 — Learned immediate-inverse suppression

- v15'in component-motion eşleşmesi çevrim içi öğrenmeye taşındı; en az iki
  gözlemle doğrulanan zıt hareket action'ı, önceki action nesneyi hareket
  ettirdiyse yalnız eşit type adayları arasından çıkarıldı.
- Reward/visit seçimi, dead-action, reset novelty, ACTION6 hedefleri ve
  `MAX_ACTIONS=200` korunarak tek policy değişkeni test edildi.
- Deterministik 10-seed ortalaması: **0.066382**; medyan `0.044254`;
  non-zero `9/10`, oyun kapsamı 6 (`cd82`, `lp85`, `m0r0`, `r11l`, `sp80`,
  `vc33`). v10 referansı `0.083151`, `0.079469`, `10/10` ve 6 oyun idi.
- 1001 ve 1008 iyileşti; 1002/1003 değişmedi. Buna karşılık 1005 sıfırlandı,
  güçlü 1004/1006 geriledi ve genel dayanıklılık düştü.
- Karar: Anlık ters hareketi bastırmak bazı rotaları hızlandırsa da gerekli
  geri dönüşleri de engelledi; reddedildi, submit edilmedi ve v10'a dönüldü.
- Kaggle public: uygulanmadı.

### v17 — Evidence-gated goal-directed movement

- ACTION1–4 sonrası aynı renk ve normalize shape ile eşleşen component hareketi
  izlendi; yalnız iki farklı yön action'ına beklenen eksende tepki veren benzersiz
  component geçici kontrollü nesne kabul edildi.
- Kontrollü nesne, diğer henüz denenmemiş foreground component'lere Manhattan
  mesafesini azaltan yönlerle götürüldü; belirsizlikte veya üç ilerlemesiz adımda
  v10 policy'ye dönüldü. ACTION6, reward/visit, dead-action ve novelty korundu.
- Deterministik 10-seed ortalaması: **0.072919**; medyan `0.040854`;
  non-zero `10/10`, oyun kapsamı 6 (`cd82`, `lp85`, `m0r0`, `r11l`, `sp80`,
  `vc33`). v10 referansı `0.083151`, `0.079469`, `10/10` ve 6 oyun idi.
- Güçlü yeni sinyal: 1004 `0.286408`, 1007 `0.113527`; 1001 ve 1009 v10 ile
  aynı kaldı. Buna karşılık koruma seed'leri 1002 `0.115842`, 1005 `0.036575`,
  1006 `0.000320` seviyesine geriledi.
- Karar: Amaçlı hareket bazı rotalarda büyük sıçrama yarattı, fakat genel hedef
  seçimi yeterince güvenilir değil; kabul kriterini geçmedi, submit edilmedi ve
  v10'a dönüldü.
- Kaggle public: uygulanmadı.

### v18 — Delayed goal controller

- v17 controller değişmeden korundu; tek değişken olarak her level'ın ilk 30
  action'ında saf v10 çalıştırılıp controller daha sonra etkinleştirildi.
- Amaç, v10'un hızlı başarı rotalarını korurken v17'yi yalnız çözülmemiş
  seviyelerde fallback olarak kullanmaktı.
- Deterministik 1001–1010 skorları v10 ile seed bazında birebir eşleşti:
  ortalama **0.083151**, medyan `0.079469`, non-zero `10/10`, oyun kapsamı 6.
- Sonuç, 30-action kapısının güçlü seed kayıplarını tamamen önlediğini fakat
  controller'ın davranışsal katkısını ve v17 kazançlarını da yok ettiğini gösterdi.
- Karar: Nötr; ek performans sağlamadı, submit edilmedi ve v10'a dönüldü.
- Kaggle public: uygulanmadı.

### v19 — Goal-controller telemetry audit

- v17 action selection birebir korunarak controller doğrulama zamanı, hedef
  başlangıç mesafesi, plan adımları, ilerleme ve bitiş nedeni `[PLAN]` olarak
  loglandı; telemetry RNG tüketmedi ve policy'ye geri beslenmedi.
- Deterministik 1001–1010 skorları v17 ile seed bazında birebir eşleşti;
  telemetry'nin davranışsal olarak nötr olduğu doğrulandı.
- 129 controller doğrulaması ve 7.762 tamamlanan plan kaydedildi. Bitişler:
  `target_lost=7012` (`%90.3`), `stall=522`, `game_over=190`, `contact=38`.
- `target_lost` planları ortalama yalnız `1.29` action sürdü; exact renk+shape
  hedef kimliğinin animasyon/deformasyon altında aşırı kırılgan olduğu görüldü.
- Altı `sp80` level olayında son plan `stall` ile bittikten tam bir action sonra
  level geldi. Controller bazı rotalarda doğru bölgeye taşıyor, fakat başarı
  doğrudan kararlı hedef takibinden değil, plan sonrası fallback ile tamamlanıyor.
- Karar: Yeni policy olarak submit edilmedi; telemetry kaldırılıp v10'a dönüldü.
  Sonraki planner deneyi gecikme eşiği yerine hedef kimliği kararlılığını ele almalı.
- Kaggle public: telemetry-only, uygulanmıyor.

### v20 — Proximity target reacquisition

- v17 controller korunarak yalnız hedef takibi değiştirildi: exact renk+shape
  kimliği kaybolduğunda aynı renkte ve son centroid'e Manhattan olarak en fazla
  8 piksel uzaktaki benzersiz component'e yeniden bağlanıldı.
- Amaç, v19'da planların `%90.3`ünü bitiren `target_lost` sorununu azaltmaktı;
  controlled-object çıkarımı, hedef sırası, yön policy'si ve v10 mekanizmaları
  değiştirilmedi.
- Deterministik 10-seed ortalaması: **0.056242**; medyan `0.024240`;
  non-zero `9/10`, oyun kapsamı 6. v10 referansı `0.083151`, `0.079469`,
  `10/10` ve 6 oyun idi.
- 1001 `0.301202` ile büyük sıçrama yaptı; ancak 1002 `0.029720`, 1005 `0`,
  1006 `0.000320` oldu ve genel dayanıklılık ağır geriledi.
- Karar: Yakınlık eşleşmesi bazı rotalarda güçlü fakat aynı renkli yanlış hedefe
  bağlanabiliyor; reddedildi, submit edilmedi ve v10'a dönüldü.
- Kaggle public: uygulanmadı.

### v21 — Pure v3 policy + object-centric ACTION6

- v10'dan yalnız reset-novelty etkisi çıkarıldı: action-type exploit ve
  least-tried eşitlikleri `_novelty_tie_break` yerine saf RNG ile çözüldü.
  Object-centric ACTION6, reward/visit, dead-action, death penalty, decay ve
  `MAX_ACTIONS=200` aynen korundu.
- Deterministik 10-seed ortalaması: **0.082529**; medyan `0.070571`;
  non-zero `9/10`, oyun kapsamı 5 (`cd82`, `m0r0`, `r11l`, `sp80`, `vc33`).
  v10 referansı `0.083151`, `0.079469`, `10/10` ve 6 oyun idi.
- 1002/1005 korundu, 1006 neredeyse aynı kaldı; 1001/1003/1008/1009
  iyileşti. 1004/1007 geriledi, 1010 sıfırlandı ve `lp85` kapsamdan çıktı.
- Kaggle kernel version 8, random seed modunda gönderildi; public skor
  **0.09** oldu (`v10: 0.20`, saf `v3: 0.25`).
- Karar: Novelty'yi kaldırma hipotezi hidden sette doğrulanmadı; reddedildi ve
  agent v10'a döndürüldü.

### v22 — Delayed object-centric ACTION6 rescue

- İlk iki başarısız yaşam tamamlanana kadar ACTION6 saf 8×8 grid kullandı;
  `consecutive_failed_lives >= 2` olduğunda v10 object-centric hedeflerine
  geçti. Diğer v3.9/v10 mekanizmaları değiştirilmedi.
- Deterministik 10-seed ortalaması: **0.058281**; medyan `0.019197`;
  non-zero `9/10`, oyun kapsamı 3 (`cd82`, `r11l`, `sp80`). v10 referansı
  `0.083151`, `0.079469`, `10/10` ve 6 oyun idi.
- Sonuçlar büyük ölçüde v3.9 grid baseline'a döndü; çoğu oyunda iki failed life
  oluşmadığı için object rescue modu anlamlı biçimde devreye giremedi.
- Karar: Object targeting kazancının erken yaşamda gerekli olduğu görüldü;
  reddedildi, submit edilmedi ve v10'a dönüldü.
- Kaggle public: uygulanmadı.

### v23 — Post-death grid fallback

- İlk yaşamda v10 object-centric ACTION6 korundu; ilk `GAME_OVER` sonrasında
  ACTION6 hedefleri 8×8 grid'e geçirildi. Level başarısı failure streak'i
  sıfırladığında object mode yeniden etkinleşti; diğer policy değişmedi.
- Deterministik 10-seed ortalaması: **0.081844**; medyan `0.079469`;
  non-zero `9/10`, oyun kapsamı 6. v10 referansı `0.083151`, `0.079469`,
  `10/10` ve 6 oyun idi.
- 1001–1007 v10 ile birebir kaldı; yalnız fallback'in etkinleştiği zayıf
  seed'ler geriledi: 1008 `0.002155`, 1009 `0`, 1010 `0.013227`.
- Karar: Grid'e ölüm sonrası geçiş kurtarma sağlamadı; reddedildi, submit
  edilmedi ve v10'a dönüldü.
- Kaggle public: uygulanmadı.

### v24 — Motion-confirmed directional momentum

- Normal v10 seçimiyle gelen ACTION1–4, immediate same-color/normalized-shape
  component eşleşmesinde beklenen yönde hareket doğrulanırsa en fazla iki ek
  kez tekrarlandı. Kalıcı nesne veya hedef kimliği tutulmadı.
- ACTION5/7, ACTION6, object-centric hedefler, reward/visit, dead-action,
  reset novelty ve `MAX_ACTIONS=200` değiştirilmedi.
- Deterministik 10-seed ortalaması: **0.087468**; medyan `0.059551`;
  non-zero `10/10`, oyun kapsamı 7 (`cd82`, `lp85`, `ls20`, `m0r0`, `r11l`,
  `sp80`, `vc33`). v10 referansı `0.083151`, `0.079469`, `10/10` ve 6 oyun.
- 1001/1003/1004/1007/1008/1009 iyileşti; özellikle 1004 `0.252619`,
  1009 `0.196013` oldu. 1002/1005/1006/1010 geriledi.
- Bağımsız 1011–1020 holdout'ta eşleştirilmiş v10 kontrolü `0.070147`
  ortalama, `0.024241` medyan ve 4 oyun; v24 `0.090003` ortalama,
  `0.020518` medyan ve 6 oyun aldı. Holdout ortalama kazancı `%28.3`; yeni
  `ar25/ls20` sinyali oluştu.
- Birleşik 20-seed: v10 ortalama `0.076649`, medyan `0.038615`, non-zero
  `20/20`, kapsam 6; v24 ortalama **0.088736**, medyan **0.053194**,
  non-zero `19/20`, kapsam 8. Eşleştirilmiş sonuç: 12 kazanım, 7 kayıp, 1 eşit.
- Kaggle kernel version 9 random seed modunda gönderildi; public skor **0.16**
  oldu (`v10: 0.20`, `v21: 0.09`).
- Karar: Yönlü momentum hidden sette gerçek sinyal verdi ancak v10'u geçemedi;
  reddedildi ve agent v10'a döndürüldü.

### v25 — Momentum + object-centric, novelty yok

- v21 temel alındı: action-type eşitlikleri saf RNG ile çözüldü; reset-novelty
  policy'den çıkarıldı. v10'un same-color gerçek-pixel centroid ACTION6'sı ve
  v24'ün doğrulanmış harekette iki ek tekrar yapan momentum mantığı korundu.
- 1001–1010: v21 ortalama `0.082529`, medyan `0.070571`, non-zero `9/10`,
  kapsam 5; v25 ortalama **0.083866**, medyan `0.045636`, non-zero `9/10`,
  kapsam 6 (`cd82`, `ls20`, `m0r0`, `r11l`, `sp80`, `vc33`).
- 1011–1020 holdout: v21 ortalama `0.068600`, medyan `0.035365`, non-zero
  `9/10`; v25 ortalama **0.105066**, medyan **0.065654**, non-zero `10/10`.
  Holdout ortalama kazancı `%53.2`; `ar25/ls20` kapsamı eklendi.
- Birleşik 20-seed: v21 `0.075564` ortalama ve `0.052168` medyan; v25
  **0.094466** ortalama ve **0.058178** medyan. v25-v21 eşleştirmesi 12 kazanım,
  6 kayıp, 2 eşit; kapsam 5'ten 7'ye çıktı.
- v24 birleşik referansı `0.088736` ortalama, `0.053194` medyan ve 8 oyun idi;
  v25 ortalama/medyanda daha yüksek, kapsamda bir oyun düşük; eşleştirme
  9 kazanım, 10 kayıp, 1 eşit.
- Kaggle kernel version 10 sabit `TEST_SEED=1004` ile gönderildi; public skor
  **0.05** oldu.
- Karar: Tam 2×2 public tablo novelty'nin yaklaşık `+0.11`, momentumun yaklaşık
  `-0.04` etkisini gösterdi; v25 reddedildi ve agent v10'a döndürüldü.

### v26 — ARC-specific patch world-model pilot

- Policy değiştirilmeden `scripts/collect_world_model_data.py` ile v10
  transition'ları ham 64×64 frame, action, 8×8 coarse next-frame, level-up ve
  GAME_OVER etiketleriyle `.npz` olarak toplanabilir hale getirildi.
- `scripts/train_world_model.py` içinde 16-renk embedding, üç katmanlı CNN patch
  encoder ve iki katmanlı transformer kullanan 150.882 parametreli model eklendi.
  Değerlendirme transition-random değil, tamamen görülmemiş oyun holdout'udur.
- Seed 1001 pilotu: 25 oyundan 5.025 transition, yalnız 2 level-up ve 40
  GAME_OVER. Holdout oyunları `ar25`, `ft09`, `ls20`, `sb26`, `tn36`.
- Beş epoch sonunda holdout next-color accuracy `%67.48`; değişmez-frame
  persistence baseline `%99.87`. Holdout level pozitif örneği `0`; death AP
  `0.0066` (8 pozitif/1.005 transition), yaklaşık rastgele seviyede.
- Karar: Hazır/pretrained model yerine ARC-özel küçük model hattı teknik olarak
  çalıştı, ancak seyrek reward ve değişmeyen-frame baskınlığı altında yararlı
  temsil öğrenmedi. Policy'ye bağlanmadı; v10 korundu. Sonraki ML deneyi ancak
  daha çok seed ve değişim/delta ağırlıklı örnekleme ile yapılmalı.
- Kaggle public: telemetry/offline-only, uygulanmıyor.

### v27 — Residual delta world model + hindsight labels

- Policy değiştirilmeden v10 ile seed 1001–1005'ten 25.125 transition
  toplandı. Veri; 9 level-up, 185 GAME_OVER, 2.337 değişen transition ve
  6.434 değişen 8×8 hücre içerdi.
- Model `next = current + predicted_delta` biçiminde değişim maskesi ve
  değişen hücre rengini öğrendi. Level öncesi 40, ölüm öncesi 10
  transition hindsight etiketiyle ağırlıklandı; test ayrımı oyun bazlıydı.
- Görülmemiş beş oyunda değişim maskesi F1 `0`; değişen-hücre renk
  doğruluğu `%48.10`; residual rekonstrüksiyon `%97.30`, persistence baseline
  `%99.88` oldu. Holdout'ta level pozitif yoktu; death-hindsight AP `%14.59`.
- Karar: Delta hedefi v26'ya göre değişen hücrelerde sinyal öğrendi, fakat
  değişimleri güvenilir biçimde bulamadı ve baseline'ı geçemedi. Policy'ye
  bağlanmadı, submit edilmedi ve v10 korundu.
- Kaggle public: offline-only, uygulanmıyor.

### v28 — Change-mask calibration + focal loss

- v27 checkpoint'i threshold-independent olarak incelendi: change prevalence
  `0.001228`, AP `0.001457`; en iyi eşikte F1 yalnızca `0.004695` oldu. Bu,
  F1=0 sonucunun yalnızca `0.5` eşiği kalibrasyonundan kaynaklanmadığını gösterdi.
- Model, veri, sampler ve oyun-bazlı holdout sabit tutularak change-mask
  weighted BCE kontrolü ile `gamma=2` focal loss, aynı training seed'inde
  eşleştirildi. v27 zaten `pos_weight<=50` ve changed-transition oversampling
  kullandığından focal terimi gerçek tek değişken oldu.
- Sabit-seed BCE kontrolü: change AP `0.002958`, en iyi F1 `0.009532`.
  Focal: AP **`0.005661`**, en iyi F1 **`0.051216`**; change prevalence'a
  göre AP yaklaşık `4.6×` oldu. Değişen-hücre renk doğruluğu `%23.04`, en
  iyi-eşik rekonstrüksiyonu `%99.80`, persistence ise `%99.88` kaldı.
- Karar: Focal loss "nerede" sinyalini belirgin biçimde iyileştirdi; ancak
  threshold test seti üzerinde seçilmesine rağmen persistence geçilemedi ve
  renk başlığı initialization'a karşı kararsız kaldı. Policy'ye bağlanmadı,
  submit edilmedi ve v10 korundu.
- Kaggle public: offline-only, uygulanmıyor.

### v29 — Background-preserving palette augmentation

- v28 focal modelinde yalnızca train transition'larına palette augmentation
  eklendi. Her örnekte dominant background sabit tutuldu; kalan 15 renk aynı
  permütasyonla frame, coarse-before ve coarse-after'a uygulandı. Holdout'a
  augmentation uygulanmadı.
- Training seed 27/28/29 için aynı initialization ve sampler sırasıyla
  augmented/non-augmented eşleştirmesi yapıldı. Kontrol → augmentation
  ortalamaları: change AP `0.004111 → 0.001975`, en iyi F1
  `0.024163 → 0.005153`, değişen-hücre renk doğruluğu
  `%26.50 → %48.69`.
- Renk doğruluğu standart sapması `%4.20`den `%0.43`e indi; palette
  augmentation renk başlığını hem iyileştirdi hem stabilize etti. Buna karşın
  change localization her üç seed'de geriledi ve persistence geçilemedi.
- Karar: Renk genellemesi hipotezi doğrulandı, fakat ortak encoder üzerinde
  localization ile negatif trade-off oluştu. v29 reddedildi; policy'ye
  bağlanmadı, submit edilmedi ve v10 korundu.
- Kaggle public: offline-only, uygulanmıyor.

### v30 — Factorized localization and delta-color encoders

- Change localization orijinal palette ile focal loss kullanan ayrı bir
  encoder'a; delta-color tahmini background-preserving palette augmentation
  kullanan ikinci encoder'a ayrıldı. Toplam model 301.894 parametre oldu.
- 25 oyun 15 train, 5 validation ve 5 dokunulmamış test oyunu olarak ayrıldı;
  change threshold yalnızca validation'da seçilip teste sabit uygulandı.
  Training seed 27/28/29 ile üç tekrar yapıldı.
- Test ortalamaları: change AP `0.001523`, validation-threshold F1
  `0.005787`, değişen-hücre renk doğruluğu `%48.52`, rekonstrüksiyon
  `%99.60`; persistence `%99.88` idi. Renk doğruluğu std `%0.78` ile stabil
  kaldı.
- Validation change prevalence `%0.800`, test prevalence `%0.123` oldu.
  Validation AP/F1 ortalamaları `0.026923/0.116381` iken testte keskin
  gerileme, oyunlar arası change-rate ve skor kalibrasyonu kaymasını gösterdi.
- Karar: Encoder ayrımı v29'un renk genellemesini korudu fakat localization'ı
  genelleştirmedi; persistence yine geçilemedi. v30 reddedildi, policy'ye
  bağlanmadı, submit edilmedi ve v10 korundu.
- Kaggle public: offline-only, uygulanmıyor.

### v31 — Life-boundary v3/v10 policy portfolio

- Her oyunun ilk yaşamı saf v3 ile başlatıldı: v3 reward/explore policy ve
  yalnızca 8×8 ACTION6 grid kullanıldı. İlk GAME_OVER sonrası v3'ün tüm
  visit/value/dead-action ve RNG state'i atılıp bağımsız, taze v10'a geçildi;
  yaşam içinde policy değiştirilmedi.
- 1001–1010: ortalama `0.062812`, medyan `0.039605`, non-zero `9/10`.
  Saf v3 referansı `0.056033/0.025785/7/10`; v10 referansı
  `0.083151/0.079469/10/10` idi.
- 1011–1020 holdout: v31 ortalama `0.101020`, medyan `0.099580`, non-zero
  `9/10`; v10 `0.070147/0.024241/10/10` idi. Birleşik 20-seed'de v31
  `0.081916` ortalama, `0.060288` medyan ve `18/20` non-zero; v10
  `0.076649/0.038615/20/20` idi.
- V31 yalnızca 3 oyunda level buldu (`cd82`, `r11l`, `sp80`); v10 kapsamı 6
  oyundu. Toplam 76 level geçişinin yalnızca 2'si ilk-yaşam v3'ten, 74'ü
  GAME_OVER sonrası v10'dan geldi.
- Karar: Ortalama ve medyan iyileşti ancak kapsam/non-zero dayanıklılığı
  bozuldu; kazanç gerçek portfolio sinerjisinden çok taze v10 RNG/reset akışına
  bağlı göründü. Reddedildi, submit edilmedi ve agent v10'a döndürüldü.
- Kaggle public: uygulanmadı.

### v32 — Empirical per-game action priors

- Kontrollü v10 seed 1001–1020 loglarından oyun/action prior'ları çıkarıldı.
  Level artışından önceki son 40 action pozitif, hiç level bulmayan aynı
  oyun-seed koşuları negatif örnek kabul edildi; en az 3 bağımsız başarı
  seed'i ve muhafazakâr sinyal gücü şartı uygulandı.
- v10 policy aynen korunarak prior yalnızca eşit action-type adaylarında
  tie-break yaptı. Aktif sinyaller `r11l: ACTION6 > ACTION3` ve
  `sp80: ACTION2 > ACTION1`; ACTION6 koordinat seçimi değişmedi.
- Tamamen yeni 1021–1040 holdout'ta saf v10 kontrolü: ortalama `0.039889`,
  medyan `0.022155`, non-zero `17/20`, kapsam 6 oyun. v32: ortalama
  **`0.117535`**, medyan **`0.110168`**, non-zero **`20/20`**, aynı 6 oyun.
  Eşleştirilmiş sonuç 18 kazanım, 2 kayıp, 0 eşit oldu.
- Etki oyun bazında zıt: `r11l` level başarısı `9/20 → 20/20` çıktı;
  `sp80` `9/20 → 2/20` geriledi. Toplam kazanç r11l sinyalinin güçlü ve
  yeni seed'lere genellenebilir olduğunu, sp80 prior'ının ise zararlı olduğunu
  gösterdi.
- Karar: v32 ilk kez yeni 20-seed holdout'ta büyük ve tutarlı artış verdi;
  submission adayı olarak tutuldu. Bir sonraki kontrollü ablation yalnızca
  zararlı sp80 prior'ını kaldırmalı ve yeni seedlerde test edilmeli.
- Kaggle public: henüz uygulanmadı.

### v33 — Validated r11l-only action prior

- v32'den yalnızca zararlı `sp80` prior'ı çıkarıldı; tek aktif prior
  `r11l: ACTION6 > ACTION3` olarak kaldı. v10'un diğer tüm davranışları ve
  diğer 24 oyundaki RNG akışı korundu.
- İkinci, tamamen yeni 1041–1060 holdout'ta saf v10 kontrolü: ortalama
  `0.048438`, medyan `0.022353`, non-zero `17/20`, kapsam 5 oyun. v33:
  ortalama **`0.151264`**, medyan **`0.151475`**, non-zero **`20/20`**,
  aynı 5 oyun. Eşleştirilmiş sonuç 19 kazanım, 1 kayıp, 0 eşit.
- `r11l` level başarısı `7/20 → 20/20` çıktı. Prior kaldırılan
  `sp80` kontrolle birebir `10/20 → 10/20` kaldı; böylece v32'deki sp80
  regresyonu temizlendi.
- Aynı r11l sinyali iki ardışık, toplam 40 unseen seed'de güçlü yerel
  genelleme gösterdi; kernel version 11 olarak submit edildi.
- Kaggle public: **0.12** (`v10: 0.20`, saf `v3: 0.25`).
- Karar: Oyun-kimlikli prior yerel yeni seed'lerde tutarlı olmasına rağmen
  Kaggle dağılımına genellenmedi. v33 reddedildi; bu sonuç seed holdout'unun
  aynı oyunlar içindeki varyansı ölçtüğünü, hidden oyun/genel dağılım
  farkını temsil etmediğini yeniden doğruladı.

### v34 — Life-local object-region coverage

- v10 component çıkarımı korunarak, eşit ACTION6 object hedefleri arasında
  o yaşamın 8×8 konumsal bölgelerinde en az tıklanan hedef tercih edildi.
  Sayaç her GAME_OVER/RESET'te temizlendi; grid fallback, reward, novelty,
  dead-action ve diğer action-type seçimleri değişmedi.
- Yeni 1061–1080 holdout'ta saf v10 kontrolü: ortalama `0.055411`, medyan
  `0.020026`, non-zero `17/20`, kapsam 4 oyun. v34: ortalama `0.066243`,
  medyan `0.026459`, non-zero `17/20`, kapsam 3 oyun. Eşleştirme 11 kazanım,
  7 kayıp, 2 eşit oldu.
- Level toplamları kontrol → v34: `sp80 8→12`, `tn36 0→2`; buna karşın
  `cd82 1→0`, `r11l 13→11`, `vc33 3→0`. Genel coverage bazı oyunlara
  yardım ederken diğer foreground etkileşimlerini bozdu.
- Karar: Ortalama `%19.5` artsa da oyun kapsamı daraldı ve kazanç farklı
  oyun ailelerine dengeli yayılmadı. Reddedildi, submit edilmedi ve agent
  saf v10'a döndürüldü.
- Kaggle public: uygulanmadı.

### v35 — Online session-level action prior

- v10 state-local değerlerine ek olarak her oyun instance'ında action type
  başına discounted reward ortalaması tutuldu. Prior ancak ilk level-up
  sonrasında ve yalnızca eşit type adaylarında etkinleşecek şekilde tasarlandı;
  game ID veya oyunlar arası bilgi kullanılmadı.
- Yeni 1081–1100 holdout'ta saf v10 ve v35 tüm 20 seed'de birebir aynı kaldı:
  ortalama `0.070012`, medyan `0.030889`, non-zero `20/20`, kapsam 6 oyun;
  eşleştirme 0 kazanım, 0 kayıp, 20 eşit.
- Toplam 36 oyun-seed ilk level buldu, fakat hiçbir koşuda ek level
  (`levels_completed > 1`) oluşmadı. 200-action horizon içinde başarı sonrası
  prior'ın etkileyebileceği pratik bir karar alanı bulunmadı.
- Karar: No-op; hipotez mevcut evaluation horizon'unda test edilebilir fayda
  üretmedi. Reddedildi, submit edilmedi ve agent saf v10'a döndürüldü.
- Kaggle public: uygulanmadı.

### Saf v3 baseline restorasyonu

- Araştırma varyantları kapatılarak agent, v10'dan reset-novelty ve
  object-centric ACTION6 katmanları çıkarılıp saf 8×8 ACTION6 grid'e
  döndürülerek yeniden kuruldu. Reward/explore, dead-action, decay ve
  `MAX_ACTIONS=200` tarihî v3 ile aynı tutuldu.
- Seed 1001–1010 regression'unda toplam yaklaşık 49.890 action satırının
  tamamı tarihî `v3_seed*.log` dosyalarıyla birebir eşleşti. Her seed'in
  aggregate skoru da tam aynıydı; ortalama `0.056033`, medyan `0.025785`.
- Karar: Rekonstrüksiyon exact doğrulandı. Saf v3 yeniden ana submission
  baseline'ı olarak sabitlendi; `TEST_SEED=None`.

### v36 — Global-motion confirmed directional burst

- Saf v3 üzerinde ACTION1–4 sonrası foreground occupancy maskesinde eklenen
  ve çıkarılan piksellerin centroid kayması beklenen yönle uyuşursa aynı action
  bir kez tekrarlandı. Component, renk, game ID veya nesne kimliği kullanılmadı.
- Yeni 1101–1120 holdout'ta saf v3 kontrolü: ortalama `0.041234`, medyan
  `0.008847`, non-zero `11/20`, kapsam 2 oyun. v36: ortalama `0.011648`,
  medyan `0`, non-zero `5/20`, kapsam 3 oyun; 3 kazanım, 11 kayıp, 6 eşit.
- 8.722 momentum trigger'ı oluştu. Global mask farkı UI ve birden fazla
  nesnenin değişimini oyuncu hareketi sandı; `cd82` level toplamı `3→0`,
  `sp80` `10→3` geriledi. Yeni `cn04/m0r0` sinyali kaybı telafi etmedi.
- Karar: Global motion ölçümü yeterince ayrıştırıcı değil; kesin biçimde
  reddedildi, submit edilmedi ve agent exact saf v3'e döndürüldü.
- Kaggle public: uygulanmadı.

### v37 — Persistent exact text-grid reasoning harness

- NVIDIA AVO'nun public ARC-AGI-3 sonucundan hareketle submission policy'den
  ayrı, uzun-ufuklu model araştırması için `scripts/text_grid_harness.py`
  eklendi. Saf v3 agent ve `TEST_SEED=None` değiştirilmedi.
- Harness tek bir oyunu tam 64×64 hex metin grid'i olarak sunuyor; her action
  sonrasında değişen hücre sayısı, bounding box ve renk geçişlerini özetliyor.
  JSON action protokolü ACTION1–7, RESET ve ACTION6 koordinatlarını destekliyor.
- Hipotezler, olgular ve başarısız fikirler oyun bazlı JSON bellekte kalıcı
  tutuluyor. `--compact` otomatik çıktılarda tam grid'i kaldırıyor; `observe`
  komutu gerektiğinde exact grid'i yeniden veriyor.
- `dc22` üzerinde gerçek ortam smoke test'i geçti: ortam açılışı, kompakt
  gözlem, RESET, transition kaydı ve hipotez yaz/oku round-trip doğrulandı.
- Karar: Bu bir submission sürümü değil, model-bağımsız altyapı adımıdır.
  Sonraki deney, persistent bir frontier coding/reasoning modelini bu JSONL
  döngüsüne bağlayıp tek oyunda action verimliliği ve level başarısını ölçmek.
- Kaggle public: uygulanmadı.

### v38 — Persistent Codex text-grid controller

- v37 harness'e ayrı bir `scripts/codex_grid_agent.py` controller eklendi.
  Exact grid ve transition geçmişi read-only Codex CLI oturumuna veriliyor;
  strict JSON şemasıyla tek action alınıyor ve aynı session ID her tur resume
  ediliyor. Submission agent değiştirilmedi.
- `dc22` üzerinde önce tek-action entegrasyon testi, ardından temiz ve en fazla
  20-action oturum çalıştırıldı. Tüm 20 karar aynı persistent model session'ında
  üretildi; 20/20 state `NOT_FINISHED`, tamamlanan level `0/6` oldu.
- Action dağılımı: `ACTION1=9`, `ACTION4=6`, `ACTION6=4`, `ACTION3=1`.
  20 transition'ın 17'si gerçek board hareketi/dönüşümü içerdi. ACTION6 ile
  tur 5'te 97, tur 16'da 49 hücrelik iki büyük yapı dönüşümü keşfedildi.
- Model yön semantiğini deneyle doğruladı, etkisiz hareketten sonra planını
  değiştirdi ve `e` parçasını açtığı koridorlarda uzun, tutarlı bir rota boyunca
  taşıdı. Buna rağmen 20-action bütçesinde ilk level'a ulaşamadı.
- Karar: Uzun-ufuklu algı/hipotez/plan döngüsü teknik olarak doğrulandı ve
  rastgele keşiften niteliksel olarak ayrıştı; fakat skor sinyali henüz yok.
  Bir sonraki değerlendirme daha uzun tek-oyun bütçesi ve aynı başlangıç için
  saf v3 action-verimliliği kontrolü olmadan submission adayı sayılmamalı.
- Çıktılar: `logs/v38/dc22.jsonl`, `memory/v38/dc22.json`.
- Kaggle public: uygulanmadı.

### v39 — 60-action persistent-memory Codex run

- `dc22` temiz bir ortamda, v38'in oyun belleği korunarak ve yeni tek bir
  persistent Codex session'ıyla en fazla 60 action çalıştırıldı. Exact grid,
  transition geçmişi ve kalıcı facts her tur modele verildi.
- İlk level tam **20. action'da** tamamlandı. Koşu 60 action sonunda
  `levels_completed=1/6`, `state=NOT_FINISHED` ile bitti; ikinci level'da
  ilerleme sağlandı fakat bütçe içinde tamamlanamadı.
- Action dağılımı: `ACTION4=21`, `ACTION3=14`, `ACTION1=13`, `ACTION6=8`,
  `ACTION2=4`. 60 transition'ın 59'u en az 8 board hücresi değiştirdi.
  Level geçişi 1.099 hücrelik tam-sahne dönüşümüyle doğrulandı.
- Kalıcı bellek önceki rotanın daha hızlı tekrarını sağladı: ilk koşuda yaklaşık
  18 action alan aynı ara konuma bu kez yaklaşık 13 action'da ulaşıldı. Ancak
  önceki episode'un konum bilgisinin stale kalması ilk action'da bir hata
  yarattı; kalıcı kurallar ile episode-local state gelecekte ayrılmalı.
- Değişmemiş saf v3 kontrolü aynı `dc22` ve 60-step sınırında çalıştırıldı:
  `levels_completed=0`, aggregate `0.0` (runner başlangıç çağrısı dahil 61
  action raporladı). Böylece Codex bu tek koşuda `1 level / 20 action`, saf v3
  ise `0 level / 60 step` sonucu verdi.
- Karar: İlk doğrudan baseline üstünlüğü ve gerçek skor sinyali elde edildi;
  ancak bu yalnızca tek oyun/tek koşudur. Genelleme için farklı, belleksiz bir
  public oyunda aynı protokol tekrarlanmadan submission yaklaşımı sayılmamalı.
- Çıktılar: `logs/v39/dc22_codex60.jsonl`,
  `logs/v39/dc22_v3_60.log`; güncellenen bellek `memory/v38/dc22.json`.
- Kaggle public: uygulanmadı.

### v40 — Three-game cold-start Codex generalization gate

- `dc22` dışında, birbirinden ve önceki bellekten bağımsız üç cold-start oyun
  seçildi: `sp80`, `r11l`, `vc33`. Her Codex koşusu tek persistent session ve
  en fazla 60 action kullandı; her oyunda değişmemiş saf v3 ayrıca 60 step
  kontrol olarak çalıştırıldı.
- Önceden tanımlanan geçit: Codex'in en az 2/3 oyunda saf v3'ten daha fazla
  level tamamlaması veya aynı level'a belirgin biçimde daha az action ile
  ulaşması. Sonuç yalnızca **1/3** olduğu için geçit başarısız oldu.
- `sp80`: Codex 24 action'da GAME_OVER, `0` level; saf v3 60 stepte `0`
  level. Codex transition'larının 17/24'ü gerçek hareket içerdi, fakat uzun
  yön dizisi hedefe dönüşmedi. Üstünlük yok.
- `r11l`: Codex ilk level'ı **32. action'da** tamamladı ve 60 action sonunda
  `1/4` seviyede kaldı; saf v3 `0` level. Codex'in 60 action'ının tamamı
  ACTION6 idi; 48/60 transition anlamlı değişim, 39 büyük dönüşüm içerdi.
  Bu oyunda açık üstünlük var.
- `vc33`: Codex 50 action'da GAME_OVER, `0` level; saf v3 60 stepte `0`
  level. İlk altı turda üç büyük dönüşüm bulmasına rağmen sonraki tıklamaların
  47/50'si en fazla iki hücre değiştirdi; dönüşüm keşfi amaç/rota çıkarımına
  dönüşmedi. Üstünlük yok.
- Ana bulgu: Frontier text-grid reasoning cold-start'ta etkileşim ve yapısal
  dönüşüm keşfedebiliyor, fakat bu yetenek oyun hedefini güvenilir biçimde
  çıkarmaya yetmiyor. `dc22` başarısı genel bir 3-oyun kalıbı olarak
  doğrulanmadı; v41 offline planner yatırım geçidi açılmadı.
- Çıktılar ve bellekler: `logs/v40/`, `memory/v40/`.
- Kaggle public: uygulanmadı.

### v41 — Three-policy life portfolio

- Önceki önerinin ilk iki katmanının v31 ile çakıştığı tespit edildi. Tek yeni
  katkı olarak üçüncü ve sonraki failed life'larda altışar action'lık
  `up → right → down → left` blokları kullanan directional systematic
  controller eklendi. İlk life saf v3, ikinci life same-color component-centroid
  ACTION6, sonraki life'lar directional controller kullandı; game ID yoktu.
- Fresh 1121–1130 setinde aynı seedlerle saf v3 kontrolü ve v41 eşleştirildi.
  Saf v3: ortalama `0.088696`, medyan `0.050190`, non-zero `9/10`, kapsam 3,
  toplam 11 level. v41: ortalama `0.090606`, medyan `0.058469`, non-zero
  `8/10`, kapsam 4, toplam 11 level.
- Paired sonuç yalnız **2 kazanım, 5 kayıp, 3 eşit** oldu. Küçük ortalama
  artışı seed 1122 (`+0.108077`) ve 1129 (`+0.020415`) taşıdı; buna karşılık
  1121, 1123 ve 1128 belirgin geriledi.
- Oyun toplamları saf v3 → v41: `sp80 9→5`, `ar25 1→1`, `cd82 1→3`,
  `r11l 0→2`. Portfolio kapsamı bir oyun genişletse de en güçlü ve en sık
  tekrarlanan `sp80` sinyalinin dört level'ını kaybetti; non-zero oranı düştü.
- Karar: Önceden belirlenen güçlü-seed/oyun koruma şartını geçmedi. v31'in
  kırılganlığını üçüncü directional kol çözmedi; v41 reddedildi, submit
  edilmedi ve agent exact saf v3'e döndürüldü.
- Çıktılar: `logs/v41/`.
- Kaggle public: uygulanmadı.

### v42 — Published Duck/TAAF reproduction track

- Mevcut saf v3 agent değiştirilmeden, Tufa Labs'ın yayımladığı Duck harness
  `vendor/duck-harness` altında ayrı bir araştırma/submission hattı olarak
  sabitlendi (upstream commit `7652836056c59e044f093e3c13ed7438c814169e`).
- Mimari, ham tek-action policy yerine Qwen3.6-27B-FP8 + yerel vLLM, ASCII grid,
  component segmentation, geçiş geçmişi ve çok-action Python aracı kullanan
  uzun-ufuklu bir coding-agent döngüsüdür.
- Gerekli Kaggle girdilerinin erişimi doğrulandı: vLLM wheelhouse ve yaklaşık
  35.9 GB model snapshot dataset'i. Notebook internet kapalı ve tek
  `NvidiaRtxPro6000` accelerator ile paketleniyor.
- Kilitli temel bağımlılıklar kuruldu; model indirilmedi ve GPU inference
  çalıştırılmadı. `make duck-package` yerel dry-run bundle, `make duck-push`
  ise açıkça istendiğinde private dataset/notebook yüklemesi için eklendi.
- Dry-run 25 resmi oyun, 1 pass, concurrency 28, oyun başına 132 dakika ve
  deney başına 540 dakika ayarlarıyla başarıyla üretildi. Kernel metadata üç
  girdiyi doğru bağladı: source bundle, wheelhouse ve model snapshot.
- Doğrudan ve ana Makefile wrapper'ı üzerinden iki başarılı paketleme çıktısı:
  `logs/v42/duck-dry-run/20260823_155347_duck-v42/kaggle/` ve
  `logs/v42/duck-dry-run/20260823_155507_duck-v42/kaggle/`.
- Private Kaggle kaynak dataset'i `ayagler/taaf-duck-v42-source` ve notebook
  `ayagler/duck-v42` version 1 olarak push edildi. Notebook normal Kaggle
  çalıştırmasında model/vLLM kurulumunu geçti, fakat offline oyun dizinini
  `__auto__` bırakan private notebook varyantı nedeniyle oyunlar başlamadan
  `ERROR` ile durdu; `submission.parquet` oluşmadığı için submit edilmedi.
- Yayımlanmış share varyantının dry-run'ı ayrıca üretildi. Bu varyant normal
  Save & Run'da competition `environment_files` dizinini açıkça kullanıyor,
  gerçek rerun'da ise canlı gateway'e geçiyor. Ana Duck paketleme/push
  hedefleri `KAGGLE_MAKE_SHARE_VERSION=true` ile bu varyanta sabitlendi.
- Push çıktısı: `logs/v42/duck-dry-run/20260823_171311_duck-v42/`.
- Düzeltilmiş share notebook version 2 normal Save & Run'da `COMPLETE` oldu:
  25/25 oyun, yerel ortalama `2.12`, medyan `0.04`, toplam 4.216 action ve
  1.569.689 token. 15 oyunda en az bir level, toplam 21 level tamamlandı.
- Version 2 çıktıları `logs/v42/kaggle-output-v2/` altına indirildi;
  `submission.parquet` mevcut, beklenen dört kolona sahip ve null içermiyor.
- Competition code-submission komutu Kaggle CLI kaynağında doğrulandı:
  `--kernel ayagler/duck-v42 --version 2 --file submission.parquet` içindeki
  dosya adı yerel dummy yüklemesi değil, version 2'nin kernel output adıdır.
- Competition code-submission açık kullanıcı onayıyla başlatıldı: submission
  ref `55722664`, açıklama `v42 Duck TAAF Qwen3.6-27B FP8 reproduction`.
  İlk API yanıtı günlük kalan hakkı `0` olarak bildirse de submission listesi
  yeni kaydı doğruladı. Kaggle public skor **0.86** oldu; önceki en iyi
  `v3=0.25` sonucunun 3.44 katı ve projenin ilk büyük mimari sıçramasıdır.

### v43 — Telemetry-only cross-game RAG retrieval

- v42'nin 25 oyun, 4.216 action içeren event kayıtlarından ARC-özel mekanizma
  belleği üretildi. Policy, Duck prompt'u ve submission kodu değiştirilmedi.
- Her kayıt action ailesi, değişen hücre büyüklük sınıfı, component-count
  yönü, dominant renk geçişi ve sonuç etiketi içeriyor. Retrieval benzerliği
  `game_id` kullanmıyor; her sorgu yalnızca diğer 24 oyundan kayıt getiriyor.
- Başarı bağlamı level-up öncesi son 20, failure bağlamı GAME_OVER öncesi son
  5 action olarak hindsight ile etiketlendi. Ana değerlendirme `top-k=5`.
- Başarı bağlamı ham prevalansı `%7.40`, başarı sorgularında retrieval@5
  `%13.91`: **1.880x lift**. Sinyal k=3'te `1.963x`, k=10'da `1.633x` ile
  korundu; tek bir k seçimine bağlı değil.
- Failure prevalansı `%6.17`, retrieval@5 `%5.46`: `0.886x lift`. k=3 ve
  k=10'da da 1'in altında kaldı; mevcut structural imza ölüm/failure
  mekanizmalarını ayırmıyor.
- Retrieval tamamen cross-game; @5 başına ortalama 1.856 farklı kaynak oyun.
  Beş kısa kayıt için tahmini prompt ek yükü medyan 100 token (min 100,
  max 147), hedeflenen 300–800 token bütçesinin belirgin altında.
- Karar: Başarı belleğini sınırlı biçimde prompt'a bağlayacak v44 için pozitif
  telemetry sinyali var; failure kayıtları şimdilik enjekte edilmemeli.
- Kod: `scripts/analyze_rag_retrieval.py`; tekrar: `make rag-analyze`.
- Çıktılar: `logs/v43/` (`k3/`, ana k5 ve `k10/` sağlamlık kontrolleri).
- Kaggle public: uygulanmadı.

### v44 — Cross-game success-memory prompt injection

- v42 Duck/Qwen controller'ı üzerine yalnızca v43'te doğrulanan episodic
  başarı belleği bağlandı; model, action döngüsü, araçlar, süre ve concurrency
  ayarları değiştirilmedi.
- Son gözlenen geçiş; action ailesi, değişim büyüklüğü, component-count yönü,
  dominant renk geçişi ve değişen hücre sayısıyla temsil ediliyor. Aynı v43
  ağırlıklarıyla en yakın üç başarı kaydı seçilip prompt'a kısa analojiler
  olarak ekleniyor.
- Corpus level-up öncesi son 20 action'dan oluşuyor. Aynı zamanda failure
  penceresinde bulunan 17 çakışmalı kayıt çıkarıldı; v44'e failure belleği
  enjekte edilmiyor. Son corpus 14 oyundan 295 kayıt ve yaklaşık 73 KB.
- Oyun kimliği similarity özelliği değil. Yerel public-game değerlendirmesinde
  sorgunun kendi oyunundan kayıtlar ayrıca dışlanıyor; modele kaynak oyun adı,
  koordinat veya ham grid gösterilmiyor.
- İlk frame'de önceki geçiş bulunmadığından RAG prompt'u eklenmiyor. Sonraki
  turda tam üç analoji ve bunların kural değil, doğrulanması gereken ipuçları
  olduğu uyarısı ekleniyor.
- Statik derleme ve corpus/prompt smoke kontrolü geçti. `duck-v44` dry-run
  bundle'ı üretildi ve üç yeni dosyanın source dataset'e girdiği doğrulandı:
  `logs/v44/duck-dry-run/20260824_130206_duck-v44/`. Kaggle Save & Run
  karşılaştırması için private source dataset `ayagler/taaf-duck-v44-source`
  ve notebook `ayagler/duck-v44` version 1 yüklendi. İlk durum `QUEUED`.
- Yüklenen run bundle'ı:
  `logs/v44/duck-dry-run/20260824_131109_duck-v44/`.
- Notebook version 1 `COMPLETE` oldu. 25 public oyunda ortalama `1.99`,
  medyan `0.46`, toplam 4.211 action ve 1.650.400 token kullandı; 13 oyunda
  toplam 19 level geçti. v42'ye göre ortalama (`2.12→1.99`) ve kapsam
  (`15→13`) hafif gerilerken medyan (`0.04→0.46`) yükseldi.
- Çıktılar `logs/v44/kaggle-output-v1/` altına indirildi;
  `submission.parquet` beklenen dört kolona sahip ve null içermiyor. Prompt
  kayıtları RAG analojilerinin 25/25 oyunda kullanıldığını doğruladı.
- Competition submission oluşturuldu: ref `55746769`, açıklama
  `v44 Duck Qwen cross-game success RAG`. Kaggle public skor **0.99** oldu;
  v42'nin `0.86` skoruna göre `+0.13` mutlak ve yaklaşık `%15.1` göreli
  artış sağladı. Competition değerlendirmesi yaklaşık 9 saat sürdü.
- Kod: Duck `inference/agent/rag_success_memory.py`, corpus
  `inference/agent/rag_success_memory.json`; üretim `make rag-analyze`.
- Kaggle public: **0.99**.

### v45 — Telemetry-only RAG refinement audit

- v44 değiştirilmeden üç olası retrieval iyileştirmesi offline ve
  leave-one-game-out olarak incelendi; pahalı submission çalıştırılmadı.
- Başarılı analojinin sonraki action'ını önerme fikri reddedildi: 261 başarı
  örneğinde top-1 `%49.4`, top-3 majority `%47.5`; önceki action'ı tekrar
  etme baseline'ı `%71.3` idi.
- v42+v44 corpus birleşimi başarı lift'ini yalnız `1.963x→1.997x` artırdı;
  ortalama farklı kaynak sayısını `1.481→1.308` düşürdü ve failure lift'i
  `1.208x` oldu. Dokuz saatlik submission maliyetine değecek temiz sinyal
  vermedi.
- Top-3 kayıtları farklı kaynak oyunlardan seçmeye zorlama başarı lift'ini
  v42'de `1.963x→1.675x`, v44'te `1.887x→1.640x` düşürdü.
- Son iki geçişi sıra olarak eşleştirme de başarısız oldu: v42'de en iyi
  success lift `1.732x` ve failure lift `1.247x`; tek-geçişli v44 retrieval
  sırasıyla `1.963x` ve `0.832x` idi.
- Karar: üç aday da reddedildi. v44'ün basit tek-geçiş, top-3 başarı RAG'ı
  değiştirilmeden yeni baseline olarak korundu.
- Kaggle public: uygulanmadı.

## Güncel durum

- Agent: **saf v3 reward tracking + explore/exploit**, `TEST_SEED = None`.
- Güncel submission baseline: **v44 Duck/TAAF + cross-game success RAG**; saf
  v3 agent dosyasına bağlı değildir.
- En iyi doğrulanmış Kaggle public: **v44 — 0.99**.
- Son Kaggle public: **v44 — 0.99**.
- Ayrıntılı deney çıktıları `logs/` klasöründedir.
- Uzun-ufuklu text-grid araştırma aracı: `scripts/text_grid_harness.py`.
- Persistent model controller: `scripts/codex_grid_agent.py`.
