# Публикация весов модели (GitHub Releases)

Веса обученной модели (`*.pt`, `*.pth`, `*.onnx`) исключены из основного дерева Git-репозитория и публикуются через **GitHub Releases**.

## Как опубликовать веса после завершения Этапа 2 (обучение YOLO26n)

1. Убедитесь, что лучшие веса по метрикам `val` сохранены локально по пути `models/best.pt`, а метрики `mAP50` и `MAE` зафиксированы в `PROGRESS.md`.
2. Выполните публикацию релиза через `gh` CLI:

```bash
gh release create v0.1.0-model models/best.pt \
  --title "YOLO26n box detector v0.1.0" \
  --notes "Fine-tuned yolo26n.pt (1 class: box). mAP50=<значение>, MAE_w=<px>, MAE_l=<px>, dataset=<N> images, epochs=<E>, imgsz=<S>."
```

3. После создания релиза обновите ссылку в корневом `README.md`, чтобы пользователи могли скачать `best.pt` напрямую со страницы Releases.
