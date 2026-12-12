import { parseConfThreshold, parsePositiveNumber } from '../utils/format';

export interface ParamsFormProps {
  heightCm: string;
  pxPerCm: string;
  confThreshold: string;
  hasFile: boolean;
  isLoading: boolean;
  onHeightChange: (value: string) => void;
  onPxPerCmChange: (value: string) => void;
  onConfThresholdChange: (value: string) => void;
  onSubmit: () => void;
}

export function ParamsForm({
  heightCm,
  pxPerCm,
  confThreshold,
  hasFile,
  isLoading,
  onHeightChange,
  onPxPerCmChange,
  onConfThresholdChange,
  onSubmit,
}: ParamsFormProps) {
  const parsedHeight = parsePositiveNumber(heightCm);
  const parsedPxPerCm = parsePositiveNumber(pxPerCm);
  const parsedConf = parseConfThreshold(confThreshold);

  const heightError =
    heightCm.trim().length > 0 && parsedHeight === null
      ? 'Введите положительное число больше 0.'
      : null;
  const pxError =
    pxPerCm.trim().length > 0 && parsedPxPerCm === null
      ? 'Введите положительное число больше 0.'
      : null;
  const confError =
    confThreshold.trim().length > 0 && parsedConf === null
      ? 'Допустимо значение от 0.01 до 1.0.'
      : null;

  const isSubmitDisabled =
    isLoading ||
    !hasFile ||
    parsedHeight === null ||
    parsedPxPerCm === null ||
    parsedConf === null;

  return (
    <section className="card">
      <h2 className="card-title">2. Параметры расчёта</h2>
      <form
        className="params-form"
        noValidate
        onSubmit={(e) => {
          e.preventDefault();
          if (!isSubmitDisabled) {
            onSubmit();
          }
        }}
      >
        <div className="field">
          <label htmlFor="height-cm">Известная высота коробки (см)</label>
          <input
            id="height-cm"
            type="number"
            step="any"
            min="0.01"
            placeholder="Например, 20.0"
            value={heightCm}
            disabled={isLoading}
            onChange={(e) => onHeightChange(e.target.value)}
          />
          {heightError ? (
            <span className="field-error" role="alert">
              {heightError}
            </span>
          ) : (
            <span className="field-hint">Задаётся пользователем (подход Known Height)</span>
          )}
        </div>

        <div className="field">
          <label htmlFor="px-per-cm">Масштаб изображения (px/см)</label>
          <input
            id="px-per-cm"
            type="number"
            step="any"
            min="0.01"
            placeholder="Например, 10.0"
            value={pxPerCm}
            disabled={isLoading}
            onChange={(e) => onPxPerCmChange(e.target.value)}
          />
          {pxError ? (
            <span className="field-error" role="alert">
              {pxError}
            </span>
          ) : (
            <span className="field-hint">Количество пикселей на 1 сантиметр сцены</span>
          )}
        </div>

        <div className="field">
          <label htmlFor="conf-threshold">Порог уверенности (0.01 – 1.0)</label>
          <input
            id="conf-threshold"
            type="number"
            step="0.01"
            min="0.01"
            max="1"
            value={confThreshold}
            disabled={isLoading}
            onChange={(e) => onConfThresholdChange(e.target.value)}
          />
          {confError ? (
            <span className="field-error" role="alert">
              {confError}
            </span>
          ) : (
            <span className="field-hint">По умолчанию 0.25</span>
          )}
        </div>

        <button type="submit" className="btn-primary" disabled={isSubmitDisabled}>
          {isLoading ? (
            <span className="btn-loading">
              <span className="spinner" aria-hidden="true" />
              Выполняется расчёт...
            </span>
          ) : (
            'Рассчитать объём'
          )}
        </button>
      </form>
    </section>
  );
}
