import { useMemo, useState } from 'react';
import type { Detection } from '../api/types';
import { formatConfidence, formatNumber } from '../utils/format';

type SortKey =
  | 'id'
  | 'confidence'
  | 'width_px'
  | 'length_px'
  | 'width_cm'
  | 'length_cm'
  | 'volume_cm3';

type SortDir = 'asc' | 'desc';

export interface ResultsTableProps {
  detections: Detection[];
  selectedId: number | null;
  onSelectDetection: (id: number) => void;
}

const COLUMNS: Array<{ key: SortKey; label: string }> = [
  { key: 'id', label: 'ID' },
  { key: 'confidence', label: 'Confidence' },
  { key: 'width_px', label: 'Ширина (px)' },
  { key: 'length_px', label: 'Длина (px)' },
  { key: 'width_cm', label: 'Ширина (см)' },
  { key: 'length_cm', label: 'Длина (см)' },
  { key: 'volume_cm3', label: 'Объём (см³)' },
];

export function ResultsTable({
  detections,
  selectedId,
  onSelectDetection,
}: ResultsTableProps) {
  const [sortKey, setSortKey] = useState<SortKey>('id');
  const [sortDir, setSortDir] = useState<SortDir>('asc');

  const sortedDetections = useMemo(() => {
    const copy = [...detections];
    copy.sort((a, b) => {
      const diff = a[sortKey] - b[sortKey];
      return sortDir === 'asc' ? diff : -diff;
    });
    return copy;
  }, [detections, sortKey, sortDir]);

  const totalVolume = useMemo(
    () => detections.reduce((sum, item) => sum + item.volume_cm3, 0),
    [detections],
  );

  const handleSort = (key: SortKey) => {
    if (sortKey === key) {
      setSortDir((prev) => (prev === 'asc' ? 'desc' : 'asc'));
    } else {
      setSortKey(key);
      setSortDir('asc');
    }
  };

  return (
    <div className="table-wrapper">
      <table className="results-table">
        <thead>
          <tr>
            {COLUMNS.map((col) => {
              const isActive = sortKey === col.key;
              const indicator = isActive ? (sortDir === 'asc' ? ' ▲' : ' ▼') : '';
              return (
                <th key={col.key}>
                  <button
                    type="button"
                    className="sort-button"
                    onClick={() => handleSort(col.key)}
                  >
                    {col.label}
                    {indicator}
                  </button>
                </th>
              );
            })}
          </tr>
        </thead>
        <tbody>
          {sortedDetections.map((det) => {
            const isSelected = det.id === selectedId;
            return (
              <tr
                key={det.id}
                className={isSelected ? 'row-selected' : undefined}
                onClick={() => onSelectDetection(det.id)}
              >
                <td>#{det.id}</td>
                <td>{formatConfidence(det.confidence)}</td>
                <td>{formatNumber(det.width_px)}</td>
                <td>{formatNumber(det.length_px)}</td>
                <td>{formatNumber(det.width_cm)}</td>
                <td>{formatNumber(det.length_cm)}</td>
                <td>
                  <strong>{formatNumber(det.volume_cm3)}</strong>
                </td>
              </tr>
            );
          })}
        </tbody>
        <tfoot>
          <tr>
            <td colSpan={6}>
              <strong>Суммарный объём ({detections.length} шт.)</strong>
            </td>
            <td>
              <strong>{formatNumber(totalVolume)} см³</strong>
            </td>
          </tr>
        </tfoot>
      </table>
    </div>
  );
}
