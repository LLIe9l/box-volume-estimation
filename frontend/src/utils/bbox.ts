export interface Size2D {
  width: number;
  height: number;
}

export interface DisplayRect {
  left: number;
  top: number;
  width: number;
  height: number;
}

/**
 * Переводит координаты bbox [x1, y1, x2, y2] из пикселей исходного изображения
 * в координаты отображаемого контейнера с учётом object-fit: contain (letterbox).
 */
export function mapBboxToDisplay(
  bbox: readonly [number, number, number, number],
  naturalSize: Size2D,
  containerSize: Size2D,
): DisplayRect {
  if (
    naturalSize.width <= 0 ||
    naturalSize.height <= 0 ||
    containerSize.width <= 0 ||
    containerSize.height <= 0
  ) {
    return { left: 0, top: 0, width: 0, height: 0 };
  }

  const scale = Math.min(
    containerSize.width / naturalSize.width,
    containerSize.height / naturalSize.height,
  );

  const renderedWidth = naturalSize.width * scale;
  const renderedHeight = naturalSize.height * scale;
  const offsetX = (containerSize.width - renderedWidth) / 2;
  const offsetY = (containerSize.height - renderedHeight) / 2;

  const [x1, y1, x2, y2] = bbox;
  return {
    left: offsetX + x1 * scale,
    top: offsetY + y1 * scale,
    width: Math.max(0, (x2 - x1) * scale),
    height: Math.max(0, (y2 - y1) * scale),
  };
}
