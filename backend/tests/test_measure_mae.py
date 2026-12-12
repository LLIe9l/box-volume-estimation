"""Unit-тесты скрипта оценки MAE размеров и объёма (TDD)."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from scripts.measure_mae import (
    evaluate_image_boxes,
    load_yolo_gt_boxes,
    summarize_mae_rows,
    write_mae_outputs,
)


def test_load_yolo_gt_boxes(tmp_path: Path):
    """Чтение YOLO-разметки из .txt и перевод в пиксели [x1, y1, x2, y2]."""
    label_file = tmp_path / "img1.txt"
    label_file.write_text("0 0.5 0.5 0.2 0.4\n0 0.25 0.25 0.1 0.2\n", encoding="utf-8")

    boxes = load_yolo_gt_boxes(label_file, image_width=1000, image_height=500)
    assert len(boxes) == 2
    assert boxes[0] == pytest.approx((400.0, 150.0, 600.0, 350.0))
    assert boxes[1] == pytest.approx((200.0, 75.0, 300.0, 175.0))


def test_load_yolo_gt_boxes_missing_file(tmp_path: Path):
    """Отсутствующий файл разметки возвращает пустой список."""
    assert load_yolo_gt_boxes(tmp_path / "missing.txt", 1000, 500) == []


def test_evaluate_image_boxes_matched_and_summary():
    """Сопоставление GT и pred по IoU >= 0.5 и расчёт ошибок в px, см и см³."""
    gt_boxes = [
        (100.0, 100.0, 300.0, 200.0),  # 200x100 px -> 20x10 см, V=4000 (при h=20, scale=10)
        (400.0, 400.0, 500.0, 550.0),  # 100x150 px -> 10x15 см, V=3000
    ]
    pred_boxes = [
        (102.0, 100.0, 306.0, 204.0),  # 204x104 px -> err_w=4px (0.4см), err_l=4px (0.4см)
        (400.0, 400.0, 498.0, 552.0),  # 98x152 px -> err_w=2px (0.2см), err_l=2px (0.2см)
    ]

    rows = evaluate_image_boxes(
        image_name="sample.jpg",
        gt_boxes=gt_boxes,
        pred_boxes=pred_boxes,
        px_per_cm=10.0,
        height_cm=20.0,
        iou_threshold=0.5,
    )

    assert len(rows) == 2
    summary = summarize_mae_rows(rows, count_gt=2, count_pred=2)
    assert summary["count_matched"] == 2
    assert summary["count_gt"] == 2
    assert summary["count_pred"] == 2
    assert summary["MAE_width_px"] == pytest.approx(3.0)
    assert summary["MAE_length_px"] == pytest.approx(3.0)
    assert summary["MAE_width_cm"] == pytest.approx(0.3)
    assert summary["MAE_length_cm"] == pytest.approx(0.3)


def test_evaluate_image_boxes_empty_and_write_outputs(tmp_path: Path):
    """При отсутствии совпадений summary содержит None для MAE, но файлы создаются."""
    rows = evaluate_image_boxes(
        image_name="empty.jpg",
        gt_boxes=[(0.0, 0.0, 50.0, 50.0)],
        pred_boxes=[],
        px_per_cm=10.0,
        height_cm=20.0,
    )
    assert rows == []

    summary = summarize_mae_rows(rows, count_gt=1, count_pred=0)
    assert summary["count_matched"] == 0
    assert summary["MAE_width_px"] is None

    csv_path = tmp_path / "mae.csv"
    json_path = tmp_path / "mae_summary.json"
    write_mae_outputs(rows, summary, csv_path, json_path)

    assert csv_path.is_file()
    assert json_path.is_file()

    with csv_path.open(encoding="utf-8") as f:
        reader = list(csv.reader(f))
    assert reader[0] == [
        "image",
        "gt_id",
        "pred_id",
        "iou",
        "width_err_px",
        "length_err_px",
        "width_err_cm",
        "length_err_cm",
        "volume_err_cm3",
    ]

    saved_summary = json.loads(json_path.read_text(encoding="utf-8"))
    assert saved_summary["count_gt"] == 1
    assert saved_summary["count_pred"] == 0
