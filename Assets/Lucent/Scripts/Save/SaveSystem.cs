using System;
using System.IO;
using UnityEngine;

namespace Lucent
{
    [Serializable]
    public class SaveData
    {
        public int version = 2;
        public DandelionState plant = new DandelionState();
        public MeadowFlower[] flowers = new MeadowFlower[0];
        public float timeOfDay = 0.12f;
        public StoryState story = new StoryState();
        public WeatherState weather = new WeatherState();
        public GardenState garden = new GardenState();
    }

    /// <summary>Lưu game thành một file JSON trong thư mục dữ liệu của người dùng.</summary>
    public static class SaveSystem
    {
        private static string FilePath { get { return Path.Combine(Application.persistentDataPath, "lucent_save.json"); } }

        public static void Save(SaveData data)
        {
            try
            {
                // Ghi ra file tạm trước để không hỏng file cũ nếu bị tắt giữa chừng.
                string temp = FilePath + ".tmp";
                File.WriteAllText(temp, JsonUtility.ToJson(data, true));
                File.Copy(temp, FilePath, true);
                File.Delete(temp);
            }
            catch (Exception e)
            {
                Debug.LogWarning("Lucent: không lưu được game. " + e.Message);
            }
        }

        public static SaveData Load()
        {
            if (!File.Exists(FilePath)) return new SaveData();
            try
            {
                SaveData data = JsonUtility.FromJson<SaveData>(File.ReadAllText(FilePath));
                if (data != null && data.plant != null) return data;
            }
            catch (Exception e)
            {
                Debug.LogWarning("Lucent: không đọc được file lưu. " + e.Message);
            }

            BackUpBrokenFile();
            return new SaveData();
        }

        private static void BackUpBrokenFile()
        {
            try
            {
                File.Copy(FilePath, FilePath + ".hong", true);
                Debug.LogWarning("Lucent: file lưu bị hỏng, đã giữ một bản tại " + FilePath + ".hong và bắt đầu game mới.");
            }
            catch (Exception e)
            {
                Debug.LogWarning("Lucent: không sao lưu được file lưu bị hỏng. " + e.Message);
            }
        }
    }
}
