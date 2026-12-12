import { useEffect, useState } from 'react';
import { ApiError, predict } from './api/client';
import type { PredictResponse } from './api/types';
import { BboxOverlay } from './components/BboxOverlay';
import { ExportButtons } from './components/ExportButtons';
import { ParamsForm } from './components/ParamsForm';
import { ResultsTable } from './components/ResultsTable';
import { UploadZone } from './components/UploadZone';
import { parseConfThreshold, parsePositiveNumber } from './utils/format';

export function App() {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);

  const [heightCm, setHeightCm] = useState<string>('20');
  const [pxPerCm, setPxPerCm] = useState<string>('10');
  const [confThreshold, setConfThreshold] = useState<string>('0.25');

  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [apiError, setApiError] = useState<string | null>(null);
  const [result, setResult] = useState<PredictResponse | null>(null);
  const [selectedId, setSelectedId] = useState<number | null>(null);

  useEffect(() => {
    if (!selectedFile) {
      setPreviewUrl(null);
      return;
    }
    const url = URL.createObjectURL(selectedFile);
    setPreviewUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [selectedFile]);

  const handleFileSelect = (file: File | null, validationError: string | null) => {
    setFileError(validationError);
    setApiError(null);
    setResult(null);
    setSelectedId(null);
    setSelectedFile(file);
  };

  const handleSubmit = async () => {
    if (!selectedFile || isLoading) {
      return;
    }
    const parsedHeight = parsePositiveNumber(heightCm);
    const parsedPx = parsePositiveNumber(pxPerCm);
    const parsedConf = parseConfThreshold(confThreshold);
    if (parsedHeight === null || parsedPx === null || parsedConf === null) {
      return;
    }

    setIsLoading(true);
    setApiError(null);
    setSelectedId(null);

    const formData = new FormData();
    formData.append('file', selectedFile);
    formData.append('height_cm', String(parsedHeight));
    formData.append('px_per_cm', String(parsedPx));
    formData.append('conf_threshold', String(parsedConf));

    try {
      const response = await predict(formData);
      setResult(response);
    } catch (err) {
      setResult(null);
      if (err instanceof ApiError) {
        setApiError(err.message);
      } else {
        setApiError('Произошла непредвиденная ошибка при обработке запроса.');
      }
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="page">
      <header className="page-header">
        <h1>Оценка объёма коробок по снимку сверху</h1>
        <p className="subtitle">
          Детектирование прямоугольных коробок (YOLO) и расчёт размеров при известной высоте
        </p>
      </header>

      <main className="layout">
        <div className="controls-column">
          <UploadZone
            selectedFile={selectedFile}
            previewUrl={previewUrl}
            error={fileError}
            disabled={isLoading}
            onFileSelect={handleFileSelect}
          />
          <ParamsForm
            heightCm={heightCm}
            pxPerCm={pxPerCm}
            confThreshold={confThreshold}
            hasFile={selectedFile !== null}
            isLoading={isLoading}
            onHeightChange={setHeightCm}
            onPxPerCmChange={setPxPerCm}
            onConfThresholdChange={setConfThreshold}
            onSubmit={handleSubmit}
          />
        </div>

        <div className="results-column">
          {apiError && (
            <div className="alert alert--error" role="alert">
              {apiError}
            </div>
          )}

          {isLoading && (
            <section className="card status-card" aria-live="polite">
              <div className="spinner spinner--lg" aria-hidden="true" />
              <p>Анализируем изображение и вычисляем размеры коробок...</p>
            </section>
          )}

          {!isLoading && result && previewUrl && (
            <section className="card results-card">
              <div className="results-header">
                <div>
                  <h2 className="card-title">3. Результаты ({result.count})</h2>
                  <p className="results-meta">
                    Кадр: {result.image_width}×{result.image_height} px · Высота:{' '}
                    {result.height_cm} см · Масштаб: {result.px_per_cm} px/см
                  </p>
                </div>
                {result.count > 0 && <ExportButtons result={result} />}
              </div>

              {result.count === 0 ? (
                <div className="alert alert--info" role="status">
                  Коробки не обнаружены, попробуйте другое фото или снизьте порог уверенности.
                </div>
              ) : (
                <>
                  <BboxOverlay
                    imageUrl={previewUrl}
                    imageWidth={result.image_width}
                    imageHeight={result.image_height}
                    heightCm={result.height_cm}
                    detections={result.detections}
                    selectedId={selectedId}
                    onSelectDetection={(id) =>
                      setSelectedId((prev) => (prev === id ? null : id))
                    }
                  />
                  <ResultsTable
                    detections={result.detections}
                    selectedId={selectedId}
                    onSelectDetection={(id) =>
                      setSelectedId((prev) => (prev === id ? null : id))
                    }
                  />
                </>
              )}
            </section>
          )}

          {!isLoading && !result && !apiError && (
            <section className="card status-card">
              <p className="status-placeholder">
                Загрузите снимок коробки сверху, задайте высоту и масштаб, затем нажмите
                «Рассчитать объём».
              </p>
            </section>
          )}
        </div>
      </main>
    </div>
  );
}
