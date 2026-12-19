# LinkedIn paylaşım taslağı

AI governance üzerine çalışırken küçük ama çalıştırılabilir bir referans laboratuvarı hazırladım: **Governed Agent Lab**.

Senaryo basit: Bir çalışan, kurum içi politika belgelerine soru soruyor. Sistem önce API anahtarından rolünü belirliyor ve yalnızca erişebildiği belgeleri modele aktarıyor. Üretilen yanıt, yapılandırılmışsa HardRAG üzerinden doğrulanıyor. Karar ve kaynaklar denetim kaydına yazılıyor. Doğrulayıcı veya denetim kaydı çalışmazsa yanıt yayınlanmıyor.

Depoda mimari diyagram, üç dakikalık yerel demo, Docker/Kubernetes örnekleri ve izin, prompt injection, doğrulayıcı hatası gibi senaryoların testleri var. Örnek belgeler tamamen sentetik. Yerel demo deterministik; gerçek model ve canlı HardRAG entegrasyonu ayrıca kurulup ölçülmeli.

Bu projeyi bir müşteri uygulaması olarak değil, çözüm mimarisi ve uygulama kararlarını açıkça gösterebilen bir öğrenme laboratuvarı olarak hazırladım. Kod bağlantısı: [GitHub bağlantısını yayınladıktan sonra ekle]

#AIGovernance #SolutionArchitecture #RAG #AISecurity #MLOps

## Suggested English version

I built Governed Agent Lab, a runnable reference project for AI governance architecture. It binds API keys to roles, filters documents before inference, optionally gates candidate answers through HardRAG, and records decision metadata. Validator and audit failures block the answer. The repository includes an architecture diagram, a short local demo, deployment examples and focused tests.

The bundled documents are synthetic. Local inference is a deterministic fixture; live model quality and HardRAG evaluation require separate measurement. This is a learning and portfolio project, not a customer deployment. [Add repository link after publishing]
