# LUCENT (project mới)

Lập ngày 2026-12-24. File này là nguồn quy định duy nhất của project mới.
Tài liệu của project cũ chỉ để tham khảo, không có hiệu lực ở đây.
Trả lời người dùng bằng tiếng Việt, dễ hiểu cho người mới, ghi rõ đường dẫn file.

## 1. Game là gì

Game 3D bán chân thực, nhịp chậm, góc nhìn thứ nhất. Người chơi ở trong khu vườn của một
ngôi nhà gỗ giữa rừng Bắc Âu, chăm một cây bồ công anh từ hạt đến khi hạt bay đi, rồi đi theo
những hạt đó để khám phá khu rừng.

### Đã chốt với người dùng
- Nền tảng: PC Windows.
- Người chơi ngồi ngắm cây (tầm mắt 0,95 m) hoặc đứng dậy đi bộ (tầm mắt 1,62 m).
  Nhịp đi như người thật: không giật, không trơn tuột. Giữ Shift để chạy bộ nhẹ (3,1 m/s).
  Không nhảy, không chiến đấu.
- Mở khóa vùng nào thì chỉ đi được trong vùng đó.
- Bí ẩn của truyện là chính khu rừng, theo hướng huyền ảo. Đây chưa phải đáp án cuối:
  không giải thích trong game, để người chơi tự khám phá thêm.
- Không có nhân vật người khác, không kể về người chủ cũ hay người quen cũ.
- Bối cảnh Bắc Âu: nhà gỗ tròn, rừng vân sam, thông và bạch dương bao quanh nhà và vườn.
- Bồ công anh mọc trên ụ đất thấp, ít cỏ, sỏi đá đủ cỡ xung quanh nhưng nhỏ hơn cây.
- Lối chơi: chăm cây, ngắm cảnh thư giãn, thả hạt theo gió, sưu tầm thực vật.
- Chỉ mang một thứ từ project cũ: bông hoa vàng đã duyệt.

### Mặc định, đổi được nếu người dùng muốn
- Unity 2022.3 LTS + URP, C#. Không tự nâng phiên bản.
- Hạt mọc ở nơi gió đưa tới. Đã bỏ hai đồi thấp.
- Nhà gỗ chỉ có bên ngoài, không có nội thất.
- Mục tiêu: 60 FPS ở 1920x1080 trên máy của người dùng
  (tài liệu cũ ghi RTX 3050 4 GB VRAM, 16 GB RAM; cần kiểm tra lại). Chỉ đo khi laptop cắm sạc: chạy pin máy tụt còn khoảng 30 FPS.

## 2. Vòng chơi

1. Chăm cây: tưới bằng bình, nước múc từ thùng hứng nước mưa; để ý nắng và thời tiết.
2. Cây lớn qua 6 giai đoạn:
   hạt -> cây con -> cụm lá -> nụ -> hoa vàng -> cầu hạt trắng.
3. Chờ gió thuận, chọn lúc thả hạt.
4. Hạt bay theo hướng gió và rơi xuống vườn hoặc bãi cỏ.
5. Bồ công anh mới mọc ở chỗ hạt rơi, vườn nở vàng dần. Khi vườn đủ hoa, loài mới
   xuất hiện và được ghi vào sổ sưu tầm.
6. Đi theo hướng hạt bay, tìm ra nơi mới, loài mới và dấu hiệu lạ của khu rừng.
7. Về nhà, gieo lại một hạt trong vườn và bắt đầu vòng tiếp theo.

Không có màn thua. Bỏ bê thì cây héo, chăm lại thì cây hồi phục.

## 3. Phạm vi bản đầu tiên

| Có | Chưa làm |
|---|---|
| 1 khu vườn, 1 ngôi nhà, hàng rào, đi bộ | Nội thất |
| 1 cây bồ công anh, 6 giai đoạn | Nhiều cây chính cùng lúc |
| Chỉ số: nước, nắng, sức khỏe | Nhiệm vụ, tiền tệ, cửa hàng |
| Nắng, mưa, gió đổi hướng, thùng hứng nước mưa | Tuyết, bão, cầu vồng, dự báo |
| Ngày và đêm | Bốn mùa |
| Vài vùng rừng mở khóa dần | Thế giới mở, đi lại tự do khắp rừng |
| 11 loài cây trong sổ, vài loài vật Bắc Âu | Backend, tài khoản, chơi mạng |
| Lưu game trên máy | Bản Android |

Ý tưởng mới ghi vào Docs/Y_TUONG_SAU.md, không làm ngay.

## 4. Các mốc

Làm đúng thứ tự. Hết mỗi mốc thì dừng, đưa bằng chứng, chờ người dùng duyệt.

| Mốc | Làm gì | Đạt khi |
|---|---|---|
| M0 | Khung project, Git, scene trống | Mở và bấm Play không có lỗi |
| M1 | Vườn bằng khối thô, camera xoay 360 độ | Người dùng ưng bố cục khi nhìn quanh |
| M2 | Trọn vòng chơi bằng hình khối tạm | Chơi được từ hạt đến gieo hạt, có lưu game |
| M3 | Bồ công anh thật, cả 6 giai đoạn | Đẹp trong camera và ánh sáng của game |
| M4 | Nhà, hàng rào, đất, cỏ, ánh sáng, thời tiết | Đạt 60 FPS, người dùng duyệt ảnh trong game |
| M5 | Đi bộ và truyện: bước 1 đi bộ trong vườn, bước 2 hai chương đầu, bước 3 con suối, bước 4 níu chân người chơi, bước 5 các chương sau | Duyệt từng bước |
| M6 | Âm thanh, menu, bản Windows | File .exe chạy ngoài Unity |


Các chương:
1. Khu vườn (đã duyệt): lần thả hạt đầu, gió về phía cổng, vài hạt đợi trước cổng rồi bay vào rừng,
   then cổng tự bật ra. Cuốn sổ trên hiên có trang đầu vẽ bốn loài quanh nhà, bỏ trống tên; tìm ra cây
   thì tên được điền và trang loài đó hiện ra. Sau khi cổng mở, sổ tự có thêm trang về một loài chưa có tên.
2. Rừng bạch dương (đã duyệt): đi theo hạt tới một trảng cây, gặp vòng hoa linnea, loài mới đầu tiên.
   Mọi thân cây quanh trảng nghiêng về phía vườn. Khi về, cạnh bồ công anh có một mầm linnea
   không ai gieo. Cuối chương nghe tiếng nước ở xa.
   Sương đầu lối mòn chỉ loãng từ chiều muộn tới gần sáng, ứng với dòng đỏ "Thơm nhất khi chiều xuống".
   Chín hạt dẫn đường rồi nằm xuống giữa vòng hoa, ứng với dòng "Vẫn thiếu chín hạt".
   Hình dáng lối mòn và trảng nằm ở Glade.cs, phải khớp với build_glade.py.
3. Con suối (đã duyệt): đi thẳng vào sương thì tiếng nước lùi xa và lại ra chỗ cũ, ứng với dòng đỏ
   "Có tiếng nước. Đến gần thì lại xa hơn". Chìa khóa là "Quả có lông dính, bám vào lông thú mà đi":
   sau khi thấy mầm lạ ở nhà, trong trảng có dấu chân nai và mầm linnea dẫn tới suối. Không bao giờ cho thấy con thú.
   Loài mới: lưu ly nước. Hạt bồ công anh trôi ngược dòng, ứng với dòng "Hạt này trôi xuôi. Có thứ khác thì không".
   Hình dáng lối thú và suối nằm ở Creek.cs, phải khớp với build_glade.py.
4. Đồi thông (thượng nguồn con suối, nối với dòng đỏ trang thông về cây cao nhất) và 5. trở về nhà: mới là đề xuất.

Cốt truyện chính (đã chốt 2026-12-25): khu rừng cũng đang tìm hiểu người chơi. Câu hỏi kéo người chơi đi tiếp là
"thứ gì đang tiến dần về nhà mình?". Trong game không bao giờ giải thích.
- Chương 4 định có: từ trên đồi thấy khu vườn thứ hai giống hệt vườn nhà. Chương 5: dấu chân của chính người chơi ở nơi chưa từng đến,
  và một trang sổ về loài chưa có tên mà đặc điểm chính là thói quen của người chơi.

Bước 4 của M5, làm trước chương 4, duyệt từng phần:
1. Sổ mới (đã duyệt): chia theo vùng, bóng mực cho loài chưa gặp. Trang loài kiểu bảo tàng thay cho trang chính và trang ghi thêm: đã duyệt 2026-12-27.
2. Sinh vật: đã dựng sẻ thông vàng, ong nghệ đất, bướm vàng chanh (build_guests.py, Scripts/Guests, menu M5.6), đã duyệt; sóc và nhím làm sau.
   Ngồi yên thì chúng tới gần, chạy thì bay mất. Độ quen của chim được lưu lại. Mỗi ngày một lần cả rừng im bặt vài giây.
   Loài sống quanh năm và loài chỉ ghé mùa hè. Riêng nai sừng tấm chỉ có dấu chân, không bao giờ thấy.
3. Mỗi lần về nhà có một thứ đã khác; thả hạt thì đêm đó rừng đáp lại; để đồ lên ghế, lần sau mở game đã bị đổi.
   Bỏ chơi lâu không bị phạt, không điểm danh hằng ngày. Làm xong thì cho vài người chưa biết game chơi thử.
   Đã dựng, người dùng thấy tò mò hơn (HomeRules.cs, HomeSigns.cs, build_keepsakes.py, menu M5.7):
   - Nhặt được 8 món, để lên ghế, qua đêm hoặc lần sau mở game thì đổi thành thứ khác; bày lên bậu cửa sổ.
   - Thả hạt khi cây khỏe: đêm đó dấu chân tiến thêm một đoạn từ cổng vào tới ghế, hoặc có một bông hoa dương xỉ ở đầu lối mòn.
   - Mỗi chuyến vào sâu trong rừng: hoa ngả về phía cổng, ghế dời chỗ, đèn sáng ban ngày, vòng mầm quanh ụ đất.
   - Mọi thứ chỉ đổi khi người chơi không nhìn thấy.
4. Mưa và nguồn nước (menu M5.8, build_rain.py, Scripts/Weather): đã duyệt 2026-12-27.
   - Mưa khoảng một phần năm thời gian; giữ mưa lại khi đang có chuyện của truyện hoặc hạt đang bay. F4 gọi mưa là phím thử, bỏ khi xuất bản.
   - Mưa đổ mái xuống máng gỗ vào thùng ở góc phải nhà; bình tưới được 3 lần, cạn thì ra thùng múc. Không bao giờ bị kẹt vì hết nước.
   - Người dùng yêu cầu nước phải đúng thực tế: mm mưa mỗi giờ x diện tích mái = lưu lượng = mực nước dâng; độ cao rơi và lưu lượng quyết định
     nước văng, bọt, sóng. Công thức nằm trong RainWater.cs và SplashSim.cs, không chỉnh hình bằng cảm tính. Thùng 203 lít, bình 2 lít, dồn thời gian 12 lần.
   - Trời ẩm thì chùm lông hạt bồ công anh khép lại, không thả hạt được (có thật: Seale và cộng sự, eLife 2022). Chim, ong, bướm đi trú.
   - Chỗ dưới mái nhà khô: RainSpots.Sheltered phải khớp LucentRain.hlsl.
5. Dòng suối qua sân (menu M5.9, build_brook.py, Brook.cs, YardBrook.cs, LucentBrook.hlsl): đã duyệt 2026-12-27.
   - Người dùng chọn đường A: bên phải sân, không cắt lối đi, là nhánh tràn ra từ suối trong rừng nên đi ngược dòng là vào rừng.
   - Hiện ra sau một đêm mưa lớn khi người chơi đã gặp suối trong rừng (driftSeen), lúc không ai nhìn; rồi ở lại luôn. F6 là phím thử, bỏ khi xuất bản.
   - Người dùng chê bản đầu: suối như rãnh thoát nước, đá tròn đều như bong bóng. Suối phải rộng, hai bờ lệch nhau, có vũng sâu gờ nông; đá đủ cỡ, đủ dáng, vùi một phần.
     Ảnh sỏi và mặt đá: build_gravel.py. Đá tảng trong Brook.Boulders chép từ kết quả in ra của build_brook.py. Đi qua suối là lội nước.
   - Mưa rơi xuống mặt nước (RainOnWater trong LucentRain.hlsl, LucentRainSplash.shader, RainOnWater.cs): số giọt theo Marshall - Palmer, vòng sóng theo hệ thức sóng
     mặt nước, rồi vành nước, cột nước, giọt văng, bong bóng. Dùng chung cho suối, thùng, vũng nước, suối rừng. Tính trên card đồ họa, không tốn CPU.
   - Nước chảy vòng qua đá: build_flow.py giải dòng chảy trên đúng lòng suối và từng hòn đá, ghi T_BrookFlow và T_BrookWake cho hai mực nước (8,5 và 13,5 cm).
     Đổi đá, bờ hay đáy suối thì phải chạy lại: python3 build_brook.py -- <thư mục lmesh> <thư mục ảnh>.
   - Nước đập vào đá: gờ nước nổi khối (brook_pillow), giọt bắn (brook_spray, LucentSpray.shader), nước trườn lên mặt đá (LucentSurface). Cao u^2/2g, vẽ hơn thật 2,4 tới 3,4 lần
     để đứng nhìn xuống vẫn thấy. Độ nhám lòng suối 0,030 (sỏi sạch).
   - Nền phẳng phải khoét cả khi tính bóng (ShadowCaster), nếu không sẽ che nắng cả lòng suối.
   - Mực nước, tốc độ, độ đục tính theo lượng mưa (công thức Manning). Hình lòng suối viết ở ba chỗ, phải khớp nhau: Brook.cs, LucentBrook.hlsl, build_brook.py.
6. Đôi tay (menu M5.10, build_hands.py, Hands.cs, LucentSkin.shader, LucentWool.shader): đã duyệt 2026-12-28.
   - Người dùng chọn cách A: tay chỉ hiện khi đang làm việc. Làm bản gọn trước, sau này thêm việc (trồng trọt...) thì thêm tư thế.
   - Có bốn việc: cầm bình tưới, múc nước, cầm món đồ trên lòng bàn tay, chạm vào cầu hạt trước khi hạt bay. Chưa có tay cầm sổ, đặt đồ, mở cổng.
   - Bản đầu bị chê: tay nhỏ, không có khuỷu, cầm bình ngang ngược. Người dùng yêu cầu cánh tay, cơ, cách cầm nắm phải đúng người thật và đúng biên độ khớp.
   - ArmSolver.cs: xương dài cố định (29 và 25 cm), khuỷu 0-145, úp 80, ngửa 85, cổ tay ngửa và gập 65, nghiêng phía ngón cái 20, phía ngón út 32 (độ).
     Chọn dáng đỡ gò bó nhất; với không tới thì cúi lưng rồi khuỵu gối, không kéo dài tay. Việc mới phải kiểm tra lại các góc này.
   - Bàn tay luôn phải nhìn thấy từ mắt người chơi (bản 2 bị chê áo che hết tay). Cúi nhìn thì đầu đưa ra trước vai, bình đưa ra trước; đang làm việc thì mắt tự liếc theo tay
     (FreeLookCamera.Glance), rê chuột là thôi. Sửa tay thì phải dựng ảnh từ mắt người chơi ở nhiều độ cúi, không chỉ nhìn từ ngoài.
   - Cách cầm bình: xách thì nắm đỉnh quai, tay buông thẳng; tưới thì tay trượt ra đoạn quai phía sau, vòi chỉ từ vai phải ra trước. Mọi việc với bình dùng tay phải, món đang cầm cất vào túi.
   - Bình chỉ rời chỗ khi tay đã nắm quai. Người tự bước lại gần, khom xuống rồi mới với tay; lúc bận tay thì không đi được, vẫn nhìn quanh được.
   - Bàn tay và ống tay áo dựng từ lưới gốc MakeHuman (CC0). Bắp tay, cơ cẳng tay phồng theo sức nặng của bình, tính trong LucentWool.shader. Đổi quai trong build_rain.py thì chạy lại build_hands.py và chép số in ra vào Hands.cs, WaterCan.cs.
   - LUẬT CƠ BẢN (người dùng nhắc 2026-12-28): tay không xuyên vật, và vật không được nhúc nhích khi tay chưa nắm chặt nó. Đã nắm thì vật đi theo tay (WaterCan.Follow).
     Không với tới thì vật nằm yên và báo một câu, không bao giờ tự bay vào tay. Việc mới phải đo cả hai điều này trên từng khung hình, không chỉ nhìn ảnh.
   - Nắm phải có lực mà không làm tay to ra: bốn ngón cuộn khít quanh vật, ngón cái đè lên đầu ngón trỏ, đốt ngón và gân nổi theo sức nặng (tư thế hand_clench, _Force).
     Thịt ép theo mặt quai thật ngay trong LucentSkin.shader (_Rod, chép từ handle()).
   - Phím G đặt món đang cầm xuống đất (StoryState.laid, tối đa 6 món), phím H mở bảng tất cả các phím (GameHud.Keys). Thêm phím mới thì ghi vào bảng đó.
   - Tay áo len dày kiểu Bắc Âu, hoa văn tự vẽ (hàm chart), ướt mưa thì sẫm lại. Cánh tay chưa đổ bóng vì chưa có thân người.
7. Luống trồng (menu M5.11, build_garden.py, build_crop_textures.py, GardenBeds.cs): đang làm, duyệt từng phần.
   - Bốn cây, bốn cách nhân giống thật: đậu Hà Lan gieo hạt, khoai tây trồng củ, dâu tây ghim ngó, lý chua đen giâm cành.
   - Phần 1 (đã duyệt 2026-12-29): hai luống khung gỗ tròn ở sân trái và bốn cây lúc trưởng thành. Phần 2: các giai đoạn lớn. Phần 3: thao tác tay, tưới, thu hoạch. Phần 4: trang sổ.
   - Gỗ khung luống (build_bed_wood.py, T_WoodBed) phải sẫm và cũ hơn gỗ nhà vì phơi nắng mưa; thớ và khe nứt đục thật trên model, không chỉ vẽ trên mặt nhẵn (người dùng chê vân trơn).
   - Đất luống (build_soil.py): vụn xốp góc cạnh đủ cỡ, mờ, không có viên tròn nhẵn như sỏi. Đất ướt chỉ sẫm lại, không bóng (_Porous trong LucentSurface). Mặt luống nhấp nhô theo đúng ảnh T_Soil.
   - Phần 2 (đã dựng, chờ duyệt): cây lớn liên tục theo một con số từ 0 tới 1 (GardenView, lưu trong SaveData.garden), không tráo model. Mỗi lá, hoa, quả nhớ chỗ mọc,
     ngày sinh, ngày rụng (GrowBuilder ghi trong .lmesh bản 3), LucentCrop.shader tính hình. Lá non phải xanh, chỉ lá già mới vàng. F7 là phím thử, bỏ khi xuất bản.
   - Chỉ phiến lá được rung (độ rung ghi theo từng đỉnh); thân, cuống, đài, hoa, quả đi cùng nhau, cọc và cành giâm đứng yên. Người dùng từng bắt lỗi cành khô rung và cuống dâu bay.
     Lá, hoa, quả phải đủ chi tiết để nhìn sát mặt: hạt dâu nằm trong hố, đài có lông, nhị, nhụy, gân lá chạy tới răng cưa (build_crop_textures.py, T_FoliageCrops 4096, T_CropFruit).
   - Phần 3, người dùng chốt 2026-12-29 (chỉ cho cây trong luống, thay cho luật "không mất cây"): thiếu nước thì héo, khô từ lá gốc lên; tưới kịp thì lá tươi lại theo tỷ lệ,
     lá khô quá lâu không xanh lại; cây có thể chết hẳn. Ong bướm thụ phấn đúng loài, đúng lúc hoa nở. Thu hoạch xong đi đâu: đang chờ người dùng chọn.
   - Phần 3a (đã dựng, chờ duyệt): tưới luống bằng phím Q khi đang xách bình (phím C xách hoặc đặt bình), héo rồi khô (GardenSim.cs, tính trong LucentCrop.shader), nhổ cây chết bằng phím E (tạm, chưa có tay làm).
     Đi rừng xa thì luống khô chậm lại. F8 là phím thử bỏ khát, bỏ khi xuất bản. Còn lại: tay gieo, chôn củ, ghim ngó, giâm cành, thu hoạch, thụ phấn.
   - Các bộ phận cây không được xuyên nhau: untangle.py xoay từng lá, từng chùm quanh chỗ mọc cho tới khi hết chạm (kiểm lúc cây trưởng thành và tươi). Sửa cây thì xem dòng "con 0" khi dựng. Số đo luống viết ở hai chỗ: GardenBeds.cs và build_garden.py.
8. Tảng đá lõm (menu M5.12, build_offering.py, OfferingStone.cs, OfferingView.cs): người dùng chọn 2026-12-29, hình đã duyệt cùng ngày ("pass đá").
   - Lý do: ghế đẩu mờ nhạt và ngoài đời không ai đặt đồ lên đó. Đá lõm (älvkvarn) có thật ở Thụy Điển, dân gian từng đặt lễ vật vào hõm. Không giải thích trong game.
   - Nằm cạnh lối đi giữa ụ hoa và cổng, năm hõm đọng nước mưa theo WeatherState.puddle. Bảng hõm viết ở hai chỗ: OfferingStone.cs và build_offering.py.
   - Trao đổi với rừng đã chuyển từ ghế sang đá (đã duyệt 2026-12-29): mỗi hõm một món; qua đêm hoặc lần sau mở game luôn có ít nhất một món được đổi, món khác có thể mất (HomeRules.Swap).
     Chỗ nằm của từng món tính bằng build_rests.py, đổi hình đá thì chạy lại. Nhấc và đặt bằng đầu ngón (Hands, pinching), bàn tay đi từ trên xuống, không xuyên đá, không quá biên độ khớp.
     Đêm đầu dấu chân chỉ tới tảng đá rồi quay ra, các đêm sau mới đi quá về phía nhà.
   - Tay bắt đầu làm việc thì góc nhìn tự thôi phóng to (FreeLookCamera.Widen), nếu không người không cúi được và với không tới. Thử tay thì thử cả lúc đang lăn chuột phóng to.
   - Món đồ trên lòng bàn tay phải chạm da thật (HomeSigns.Sinks đo trên lưới bàn tay), không lơ lửng.
   - Ghế chỉ còn để ngồi, để sổ, thỉnh thoảng tự dời chỗ. Đồ của mình để trên bàn gỗ dài ngoài hiên.
   - Phần 3b (đã dựng, chờ duyệt, menu M5.13, build_table.py, PlantingTable.cs, SeedBasket.cs, GardenSoil.cs): cây giống nằm trong rổ trên bàn ngoài hiên. Người dùng chê phải đi ra đi vào lấy từng cây (2027-01-01):
     xách rổ (E) ra đặt cạnh luống (G hoặc E), đứng tại chỗ trồng hết; giữ E thì trồng liên tiếp. Việc lặp lại nhiều lần không được bắt người chơi đi tới đi lui.
     Tay hạ thẳng xuống hốc rồi gạt đất lấp lại; mặt đất chỉ đổi hình ở chỗ các ngón đang đi qua. Số cây trong rổ luôn bằng số chỗ còn trống. Mỗi gốc có tuổi riêng (_GrowA, _GrowB).
     Rổ: phía trước chừa trống cho cánh tay thò vào, cành giâm cắm bên trái, quai ngả về phía xa. Đứng lệch thì người bước về trước rổ rồi mới với tay.
     Vị trí gốc, hạt, chỗ để giống chép từ kết quả in ra (SPOTS, SEEDS, CHO). Đang trồng thì người quỳ xuống nhiều hơn chồm tới, để luôn thấy tay mình.
9. Các bước sau, làm lần lượt:
   nấm châu Âu (4 loài, mọc đúng loài cây chủ, ghi rõ độc hay không); thân người và trang phục Bắc Âu dùng chung cho mọi giới,
   đổi theo sự kiện và mùa. Rồi tới chương 4.

Mỗi trang loài là một trang bảo tàng thật (người dùng chốt 2026-12-27): vừa chơi vừa học.
- Có đường nối từ đoạn chữ tới đúng bộ phận trên hình. Lượng chữ tùy loài, không nhồi cho đầy.
- Trang bên phải phải có ít nhất ba hình phóng to có thật (hoa bổ dọc, hạt, rễ, nhánh giâm...), không để toàn chữ.
- Phải có: kích thước, nơi mọc, ăn được hay không, y học, nhân giống, dấu đóng (ăn được, ăn một phần, không ăn, có độc), nguồn ở chân trang.
- Chỉ ghi điều có thật, tra nguồn trước khi viết. Tách rõ: được cơ quan y tế ghi nhận, kinh nghiệm dân gian, chưa có bằng chứng.
  Cây độc phải nói rõ độc. Không ghi liều dùng. Chân trang luôn có câu "Để học, không tự dùng làm thuốc".
- Nội dung và nguồn từng loài nằm trong hàm book() của build_notebook.py.

Cuốn sổ là chìa khóa, không phải hướng dẫn chơi:
- Manh mối lấy từ đặc điểm thật của cây: ưa nắng hay ưa bóng, đất khô hay ẩm, mọc gần nhà hay gần nước,
  hạt đi theo gió hay theo thú. Người chơi tự suy ra nơi cần đến.
- Không viết câu ra lệnh, không chỉ hướng, không ghi số việc còn lại.
- Mực đen là quan sát thật. Mực đỏ là một dòng khó hiểu gợi sang phần sau, hiện chậm hơn.
- Không nói ai viết sổ. Mỗi dòng đỏ phải có chỗ ứng nghiệm trong một chương.
- Chia theo vùng; vùng chưa mở thì chưa có trong sổ. Loài chưa gặp là bóng mực kèm một đặc điểm. Không ghi còn thiếu mấy loài.
- Đã thử và bỏ phần "Tự thấy" (câu hỏi rồi tự trả lời khi gặp đúng lúc): người dùng thấy thừa, không hứng thú.
  Phần thưởng phải là chuyện xảy ra trong thế giới game, không phải thêm chữ trong sổ.
- Dòng đỏ còn nợ, phải làm ứng nghiệm: vết lún trong rêu bằng chân mình (chương 5); nước suối đứng lại một nhịp; thông nghe thấy nước (chương 4).

Vùng rừng chưa mở được che bằng sương ở lối vào, không dùng tường vô hình giữa chỗ trống.
Hai loại nền gặp nhau phải tan dần vào nhau theo mảng loang, không để lộ đường ranh.

## 5. Quy tắc

### Tránh lặp lại sự lộn xộn cũ
- Mỗi lúc chỉ một phiên Claude Code làm việc trên repo.
- Mỗi lúc chỉ một mốc. Không bắt đầu mốc sau khi mốc trước chưa được duyệt.
- Mỗi tài sản 3D phải vào Unity ngay trong mốc tạo ra nó.
  Nghiệm thu bằng ảnh chụp trong game, không chỉ bằng ảnh render Blender.
- Sau 2 lần sửa mà một tài sản vẫn chưa đạt thì dừng và đề xuất cách khác.
- Chỉ có 3 tài liệu: CLAUDE.md, Docs/TIEN_DO.md, Docs/Y_TUONG_SAU.md.
  Không tạo thêm báo cáo hay kế hoạch riêng.
- Script Blender đặt trong Tools/Blender/. Không tạo thư mục scratch.

### Hình ảnh
- Bán chân thực: đúng hình dáng thực vật, vật liệu và ánh sáng tự nhiên.
- Mọi bề mặt nhìn thấy rõ phải có ảnh chi tiết và độ lồi lõm (Tools/Blender/build_textures.py),
  không dùng màu trơn.
- Gỗ phải nhìn ra loại gỗ (người dùng nhắc 2026-12-29: vân và màu theo một công thức thì không ra gỗ gì). build_wood.py dựng thân cây ảo có vòng năm, lõi, giác, mắt gỗ
  rồi xẻ ván: thông đỏ (T_Pine), vân sam (T_Spruce), bạch dương (T_Birch), gỗ ngoài trời (T_WoodOld, T_Log, T_EndGrain). Mỗi món mới phải chọn một loài có thật.
- Cỏ: nền là ảnh thảm cỏ dựng thật (T_Turf, build_ground_textures.py), trên đó là bụi cỏ mảnh, ngắn, cong,
  vài đám cỏ ba lá. Không dùng lá to bản cắm rời từng chiếc.
- Không để vật này xuyên qua vật khác. Mọi bụi cây phải qua solids.clear() trước khi ghi; vật mới đặt trong cảnh phải kiểm tra
  với thân cây, đá, hàng rào, nhà. Món cầm trên tay phải giống hệt cây ngoài cảnh.
- Tránh: hoa lá đều tăm tắp, gân lá kẻ sọc song song, lá xếp tròn như sao biển,
  màu quá bão hòa, phát sáng quá mức.
- Sổ vẽ kiểu vở ghi chép tự nhiên học xưa: giấy kẻ ô cũ, nét mực gạch bóng, bút chì màu, chữ viết tay,
  chú thích có đường nối. Dựng từ chính model (render_details.py, render_notebook_plants.py, build_notebook.py).
  Font: Square Peg và Alegreya SC, đều theo giấy phép SIL OFL 1.1.
- Dựng theo ảnh thật. Ghi nguồn, tác giả và giấy phép của ảnh tham khảo.
- Lưới người gốc trong SourceArt/MakeHuman: MakeHuman, Data Collection AB, Joel Palmius, Jonas Hauquier, giấy phép CC0. Dùng cho tay, sau này cho thân và chân.

### Bông hoa đã duyệt
- Tên file: Dandelion_Cluster_v8_FullFlower_Rev1.blend
- Sao chép sang project mới, so mã SHA-256 để chắc chắn bản sao giống bản gốc.
- Giữ bản sao gốc nguyên vẹn. Tối ưu lưới và LOD làm trên một file khác.
- Thân, lá, nụ và cầu hạt dựng mới.

### An toàn
- Không sửa, xóa hay di chuyển bất cứ thứ gì trong project cũ.
- Commit trước khi thay đổi lớn. Không xóa thay đổi chưa commit.
- Không nói "đã xong" nếu chưa chạy thử. Ghi rõ: đã làm, đã kiểm tra, chưa kiểm tra.
- Render Blender lần lượt, không song song.

## 6. Thư mục

```text
Assets/Lucent/
  Art/        model, texture, material
  Prefabs/
  Scenes/     Garden.unity
  Scripts/    Core, Plant, Weather, Camera, Player, Environment, Seeds, Story, UI, Save
  Tests/
Docs/         TIEN_DO.md, Y_TUONG_SAU.md
SourceArt/    file .blend
Tools/Blender/
```
