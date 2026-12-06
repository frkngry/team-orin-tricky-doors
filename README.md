# Team Orin · Tricky Doors

BLG 521E grup projesi. **Model geliştiricisinin teslimi, canlı gözlemi alıp tek hamle öneren bir Python fonksiyonudur.** Oyun penceresini ve fareyi `live_bridge.py` yönetir. Modelin Windows kodu yazması gerekmez.

[10 sayfalık Türkçe model bağlantı rehberi](docs/Tricky_Doors_Model_Baglantisi.pdf) · [Model örneği](team_policy.py) · [Bulmaca örneği](team_lights.py) · [Testler](test_team.py)

Bu depo PDF’deki ekip kitini zaten içerir. Ayrıca ZIP indirmenize gerek yok. Model ağırlıkları dahil değildir. `score` ve `locate` başlangıçta None döndürür. Böylece kurulum sırasında kontrolsüz hamle yapılmaz.

## 1. Kurulum ve oyunsuz test

GitHub davetini kabul edin. Depo sayfasında **Code → HTTPS** adresini kopyalayın. Windows PowerShell, Git ve Python 3.10+ kullanın.

```powershell
$url = Read-Host 'GitHub HTTPS adresini yapıştırın'
git clone $url team-orin-tricky-doors
cd team-orin-tricky-doors
python -m venv .venv
$py = ".\.venv\Scripts\python.exe"
$env:PYTHONUTF8 = "1"
& $py -m pip install -r requirements-bridge.txt
& $py -m unittest test_live_bridge test_team
& $py tests/test_solvers.py
```

Yeni terminalde `$py` ve `PYTHONUTF8` değerlerini yeniden ayarlayın. İlk grupta 7 arayüz ve örnek testi, ikinci grupta 8 bulmaca testi ve 2 simülasyon var. Simülasyonlar birkaç dakika sürebilir. Steam, GPU ve API anahtarı gerekmez. Diğer arka uçlar, OCR ve VLM için isteğe bağlı paketler `requirements.txt` içinde.

## 2. Ortak model arayüzü

Proje kökünde kendi modülünüzü oluşturun. Aşağıdaki en küçük örnek yalnızca bekler.

```python
# orin_model.py
def decide(obs, bgr):
    return {"id": obs["id"], "op": "wait"}
```

Ağırlıkları bir kez yükleyin. Her çağrı aynı ana ait iki girdi alır.

| Girdi | Anlamı |
|---|---|
| `bgr` | NumPy uint8, (900, 1600, 3). RGB gerekiyorsa `bgr[:, :, ::-1].copy()`. Piksel erişimi `bgr[y, x]`. |
| `obs["id"]` | Oturum/adım. Gelen kimliği karara aynen kopyalayın. Yeni oturumda model belleğini sıfırlayın. |
| `version, size, timestamp` | Arayüz sürümü 1, [1600, 900], Unix zamanı. |
| `episode, split` | Kullanıcının verdiği bölüm ve veri grubu. Bölüm otomatik algılanmaz. |
| `candidates` | Olası [x, y] noktaları. Listede olmayan bir hedef de önerebilirsiniz. |
| `scene, inventory` | Görsel özetler ve tahmini slot, xy, item kayıtları. Eşya kimliği oturuma özgüdür. |
| `previous` | İlk adımda None. Sonrasında policy, action ve change. Önceki kararı başka model seçmiş olabilir. |

### Geçerli çıktılar

`k = obs["id"]` olmak üzere her turda bir seçenek döndürün.

| Çıktı | Etkisi |
|---|---|
| `{"id": k, "op": "tap", "xy": [800, 450]}` | Bir kez tıklar. |
| `{"id": k, "op": "drag", "xy": [310, 200], "to": [620, 350]}` | Sürükler. |
| `{"id": k, "op": "wait"}` | Turu kullanır, yeni gözlem bekler. |
| `None` | Sıra aynı turda sonraki modele geçer. Hepsi pas geçerse oturum durur. |
| `{"id": k, "op": "stop"}` | Oturumu sonlandırır. |

Koordinatlar Python int olmalı. Sol üst (0, 0), sağ alt (1599, 899). Model görüntüyü küçülttüyse ölçeği geri alın. Kırpma başlangıcını ekleyin. Fazladan alan, eski id ve ayrılmış para/ipucu bölgeleri reddedilir. Eşya seçip kullanmak veya iki tıklamayla taş taşımak için iki tur ayırın.

## 3. Hangi dosyayı geliştireceğim?

- **Genel model** · `team_policy.py` kopyasında `score(obs, rgb)` yazın. Adaylarla aynı sırada, her aday için bir sonlu sayı döndürün. En yüksek puan seçilir. Düşük güven veya kapsam dışı sahnede None döndürün.
- **Bulmaca algısı** · `team_lights.py` kopyasında `locate(obs, bgr)` yazın. Doğru sahnede `((x,y,w,h), satır, sütun)`, aksi durumda None döndürün. Örnek, ışıkları okur, `REGISTRY["lights"]` ile çözer ve ilk hamleyi hücre merkezine taşır. Oyun kurallarını ve tahtayı doğrulayın.
- **Başka çözücü** · `solvers.REGISTRY` içinde sliding, pipes, lights, maze, hanoi ve combo var. Önce sahneyi tanıyın, çözücünün beklediği durumu üretin, tek hamleyi oyuna çevirin ve sonraki kareyle doğrulayın.
- **Sekiz vezir** · `team_queens.solve` sabit taşları ve dolu hücreleri alır. Çakışmasız hedef satırlarını döndürür. Görsel tanıma ve taş taşıma henüz bağlı değil.

## 4. Önizleme ve canlı oyun

Steam’de Tricky Doors’u ve hedef bölümü kendiniz açın. Pencere görünür, tercihen 16:9 olsun. Steam katmanını kapatın. Önce yalnızca bağlantıyı, sonra önerileri deneyin.

```powershell
& $py live_bridge.py --episode 1 --steps 1
& $py live_bridge.py --episode 1 --policy team_preview:decide
```

Önizleme öneriyi terminale yazıp köprüye wait verir. Yeni modülünüzü `team_preview.py` içinde import edip model sırasına ekleyin. Yalnızca güvenilen modülleri kullanın. Model doğrudan fareye erişmemeli.

**Gerçek hamle** için uzman modeli önce, genel modeli sonra yazın. İlk None dışı yanıt seçilir. Önizlemedeki sırayı koruyun.

```powershell
$models = @("--policy", "team_lights:decide",
            "--policy", "team_policy:decide")
& $py live_bridge.py --episode 1 --split train --steps 1 @models
```

Kendi dosyanız için örneğin `--policy orin_model:decide` kullanın. Tek hamleyi doğruladıktan sonra --steps 5 ile deneyin. **probe yalnızca veri etiketidir.** Model verilirse gerçek tıklama yapabilir. Acil durdurma için fareyi sol üste taşıyın veya terminalde Ctrl+C kullanın. Odak, pencere geometrisi veya görüntü belirgin ölçüde değişirse köprü durabilir.

`main.py autopilot` ayrı bir döngüdür. Explorer ve MiniGameRunner kullanır. --policy bu yola bağlı değildir. İki döngüyü aynı anda çalıştırmayın.

## 5. Kayıt ve değerlendirme

`data/live/*.jsonl` gözlem → karar → yeni gözlem sırasını tutar. Sonraki gözlemdeki `previous.action.id` ile önceki gözlem kimliğini eşleştirin. Sonucu olmayan kararları atlayın. Ham kareler saklanmaz. `change` piksel farkıdır. Başarı için oyunun gösterdiği bölüm yüzdelerinin test ortalamasını kullanın.

Steam 1. bölüm **Locked Apartment** geliştirme için kullanıldı ve tamamlanmadı. Canlı denemede insan ve rehber yardımı vardı. Eski Magic World ayarları [örnek dosyaya](docs/magic_world.example.json) taşındı. PDF eski dosya konumundan söz eder. Aktif bölüm kataloğu kalibrasyon bekliyor. Envanterde yedi yuva varsayımı doğrulanmadı.

Aynı kayıt klasöründe train/eval ayrımı denetlenir. Takım genelinde bölümleri ortak belirleyin. Geliştirmede görülen bölümleri test skoruna, probe kayıtlarını eğitime katmayın.

## 6. Takım çalışması

1. Güncel main üzerinden `git switch -c model/kisa-ad` ile dal açın.
2. Kendi modülünüzü ve testinizi ekleyin. Doğru hamle, kapsam dışı sahne ve hatalı çıktı durumlarını sınayın.
3. Değişen dosyaları tek tek stage edin. Commit alın, `git push -u origin model/kisa-ad` çalıştırın ve main için pull request açın.
4. Açıklamaya modül adı, bağımlılıklar, ağırlıkların temin yolu, eşik, test komutu, bölüm ve gözlenen sonucu yazın. Oyunsuz test ile canlı sonucu ayrı belirtin.

API anahtarlarını, kişisel yolları, ham oyun görüntülerini, günlükleri ve model ağırlıklarını Git’e eklemeyin.
