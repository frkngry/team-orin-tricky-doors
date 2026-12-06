# Team Orin · Tricky Doors

**Tek başlangıç dosyası `main.py`.** Model geliştiriyorsanız yalnızca `models/` içinde çalışın. Önce oyunsuz örneği deneyin, sonra modelinizi bağlayıp Steam’de önizleyin.

[Modeller için ayrıntılı Türkçe rehber (PDF)](docs/Tricky_Doors_Model_Baglantisi.pdf)

## 1. Kur ve oyunsuz dene

Python 3.10+ ve Windows PowerShell kullanın. Depoyu daha önce klonladıysanız yalnızca `git pull --ff-only` ile güncelleyin.

```powershell
git clone https://github.com/frkngry/team-orin-tricky-doors.git
cd team-orin-tricky-doors
python -m venv .venv
$py = ".\.venv\Scripts\python.exe"
$env:PYTHONUTF8 = "1"
& $py -m pip install -r requirements.txt
& $py main.py live --mock --policy models.demo:decide
```

Terminalde PREVIEW ve bir tap önerisi görünür. Demo yalnızca simülasyonda ilk adayı seçer. Yeni terminalde `$py` ve `PYTHONUTF8` değerlerini tekrar ayarlayın.

## 2. Modelini bağla

1. [Puanlama](models/ranker.py) veya [tahta tanıma](models/lights.py) şablonunu `models/benim.py` olarak kopyalayın. `score` veya `locate` işlevini doldurun.
2. [POLICIES listesine](models/__init__.py) `"models.benim:decide"` ekleyin. Uzmanlar önce, genel model en sonda olsun. Önizleme ve uygulama aynı sırayı kullanır. Tek deneme için `--policy models.benim:decide` listeyi değiştirir.
3. Steam’de bölümü açın. Önizlemeyi inceleyin, ardından tek gerçek hamleyi deneyin.

```powershell
& $py main.py live --episode 1
& $py main.py live --episode 1 --apply --steps 1 --split train
```

**live yalnızca --apply ile fareyi kullanır.** Önizleme de pencereyi öne getirir. `--episode` bölümü seçmez. Şablonlar boşken herkes pas geçer ve `abstain` görünür. Ağırlıklar depoya dahil değildir.

### Model sözleşmesi

`decide(obs, bgr)` her turda bir karar üretir. `bgr` 900×1600×3 uint8 NumPy dizisidir. `obs` sahne özeti, adaylar, tahmini envanter ve önceki hamleyi içerir. Model fareye doğrudan erişmemelidir.

| Çıktı | Etki |
|---|---|
| `None` | Sıradaki modele geç |
| `{"id": obs["id"], "op": "tap", "xy": [800,450]}` | Tek tıklama |
| `{"id": obs["id"], "op": "drag", "xy": [320,200], "to": [600,350]}` | Sürükleme |
| `{"id": obs["id"], "op": "wait"}` | Yeni gözlem bekle |
| `{"id": obs["id"], "op": "stop"}` | Oturumu bitir |

Piksel koordinatları Python int, x=0..1599 ve y=0..899. Normalize girdi için `obs["candidates_uv"]` ve envanterde `uv` kullanın. `bridge.schema.pixels(u,v)` 0..1 değerlerini xy’ye çevirir. Eşya kullanımı iki turda iki tap gerektirir.

## 3. Doğrula ve paylaş

```powershell
& $py -m unittest discover
& $py tests/test_solvers.py
```

Model dalınızdan pull request açın. Beklenen hamle, kapsam dışı sahne ve hatalı çıktı için test ekleyin. Model bağımlılıklarını, ağırlık kaynağını ve gerçek oyunda doğrulanan sonucu belirtin.

### Kayıt ve güvenlik

- `data/live/` altında JSONL oluşur. Simülasyonlar `mock/` altında ayrılır. Önizlemede `proposal` öneriyi, `decision` bekleme veya durma kararını gösterir. Sonucu olmayan kararları eğitimden çıkarın.
- İsteğe bağlı `--frames` PNG kaydeder. `observation.frame` yolu JSONL klasörüne göredir. Kayıt öncesinde başka pencere ve bildirimleri kapatın. Görüntüleri, günlükleri ve anahtarları Git’e eklemeyin.
- [Ortam](bridge/env.py) içindeki `reset()` mevcut sahneyi okur, bölümü yeniden başlatmaz. `step(action)` yeni gözlem ve kareyi döndürür. Stop için None döner. Otomatik ödül veya bölüm sonu tespiti yoktur.
- [Yerleşim](bridge/layout.json) envanteri ve engellenen bölgeleri tanımlar. Yedi yuva varsayımı doğrulanmadı. Animasyon sabitlenmezse, odak kaybolursa veya `data/templates/popups/*.png` ile eşleşme varsa oturum kesilir. Popup şablonları henüz eklenmedi. Bilinmeyen pencereler kaçabilir. Acil durdurma için Ctrl+C kullanın.
- Steam 1. bölüm Locked Apartment geliştirme içindir. İnsan yardımı alındı, bölüm tamamlanmadı. Test için farklı bölümler seçin. Başarıyı oyundaki yüzdelerin ortalamasıyla ölçün. Piksel değişimi başarı puanı değildir.

### Diğer komutlar ve eski sürüm

`python main.py --help` tüm komutları listeler. `solve`, `minigame`, `graph`, `explore` ve `autopilot` korunmuştur. **Autopilot kendi ajanıyla doğrudan oynar.** live ile aynı anda çalıştırmayın. [İsteğe bağlı bağımlılıklar](docs/requirements-optional.txt)

Eski `live_bridge.py` yerine `main.py live` kullanın. `team_preview` kaldırıldı. `team_policy` → `models.ranker`, `team_lights` → `models.lights`, `team_queens` → `solvers.queens`. Sekiz vezir ve nesne eşleştirme otomatik tanımaya bağlı değildir.
