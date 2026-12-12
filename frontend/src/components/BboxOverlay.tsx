import { useEffect, useRef, useState } from 'react';
import type { Detection } from '../api/types';
import { mapBboxToDisplay, type Size2D } from '../utils/bbox';
import { formatConfidence, formatNumber } from '../utils/format';

export interface BboxOverlayProps {
  imageUrl: string;
  imageWidth: number;
  imageHeight: number;
  heightCm: number;
  detections: Detection[];
  selectedId: number | null;
  onSelectDetection: (id: number) => void;
}

export function BboxOverlay({
  imageUrl,
  imageWidth,
  imageHeight,
  heightCm,
  detections,
  selectedId,
  onSelectDetection,
}: BboxOverlayProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [containerSize, setContainerSize] = useState<Size2D>({ width: 0, height: 0 });

  useEffect(() => {
    const el = containerRef.current;
    if (!el) {
      return;
    }

    const updateSize = () => {
      setContainerSize({
        width: el.clientWidth,
        height: el.clientHeight,
      });
    };

    updateSize();

    if (typeof ResizeObserver !== 'undefined') {
      const observer = new ResizeObserver(updateSize);
      observer.observe(el);
      return () => observer.disconnect();
    }

    window.addEventListener('resize', updateSize);
    return () => window.removeEventListener('resize', updateSize);
  }, []);

  return (
    <div className="overlay-container" ref={containerRef}>
      <img
        src={imageUrl}
        alt="Результат детектирования коробок"
        className="overlay-image"
      />
      {detections.map((det) => {
        const rect = mapBboxToDisplay(
          det.bbox,
          { width: imageWidth, height: imageHeight },
          containerSize,
        );
        const isSelected = det.id === selectedId;

        return (
          <button
            key={det.id}
            type="button"
            className={`bbox-box ${isSelected ? 'bbox-box--selected' : ''}`}
            style={{
              left: `${rect.left}px`,
              top: `${rect.top}px`,
              width: `${rect.width}px`,
              height: `${rect.height}px`,
            }}
            onClick={() => onSelectDetection(det.id)}
            aria-label={`Коробка ${det.id}, объём ${formatNumber(det.volume_cm3)} см³`}
          >
            <span className="bbox-label">
              #{det.id} · {formatConfidence(det.confidence)} · {formatNumber(det.width_cm, 1)}×
              {formatNumber(det.length_cm, 1)}×{formatNumber(heightCm, 1)} см ·{' '}
              {formatNumber(det.volume_cm3, 1)} см³
            </span>
          </button>
        );
      })}
    </div>
  );
}
