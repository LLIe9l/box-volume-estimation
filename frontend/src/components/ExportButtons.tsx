import type { PredictResponse } from '../api/types';
import {
  buildCsvContent,
  buildExportFilename,
  triggerDownload,
} from '../utils/export';

export interface ExportButtonsProps {
  result: PredictResponse;
  onDownload?: (content: string, filename: string, mimeType: string) => void;
}

export function ExportButtons({
  result,
  onDownload = triggerDownload,
}: ExportButtonsProps) {
  const handleCsv = () => {
    const content = buildCsvContent(result);
    const filename = buildExportFilename('csv');
    onDownload(content, filename, 'text/csv;charset=utf-8;');
  };

  const handleJson = () => {
    const content = JSON.stringify(result, null, 2);
    const filename = buildExportFilename('json');
    onDownload(content, filename, 'application/json;charset=utf-8;');
  };

  return (
    <div className="export-actions">
      <button type="button" className="btn-secondary" onClick={handleCsv}>
        Скачать CSV
      </button>
      <button type="button" className="btn-secondary" onClick={handleJson}>
        Скачать JSON
      </button>
    </div>
  );
}
