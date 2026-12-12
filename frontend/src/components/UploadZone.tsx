import { useRef, useState } from 'react';
import { ACCEPTED_IMAGE_TYPES, validateImageFile } from '../utils/format';

export interface UploadZoneProps {
  selectedFile: File | null;
  previewUrl: string | null;
  error: string | null;
  disabled?: boolean;
  onFileSelect: (file: File | null, validationError: string | null) => void;
}

export function UploadZone({
  selectedFile,
  previewUrl,
  error,
  disabled = false,
  onFileSelect,
}: UploadZoneProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [isDragging, setIsDragging] = useState(false);

  const handleFile = (file: File | undefined) => {
    if (!file) {
      return;
    }
    const validationError = validateImageFile(file);
    if (validationError) {
      onFileSelect(null, validationError);
      return;
    }
    onFileSelect(file, null);
  };

  return (
    <section className="card">
      <h2 className="card-title">1. Снимок сверху</h2>
      <div
        className={`dropzone ${isDragging ? 'dropzone--active' : ''} ${disabled ? 'dropzone--disabled' : ''}`}
        role="button"
        tabIndex={disabled ? -1 : 0}
        aria-label="Загрузить изображение коробки сверху"
        onClick={() => !disabled && inputRef.current?.click()}
        onKeyDown={(e) => {
          if (!disabled && (e.key === 'Enter' || e.key === ' ')) {
            e.preventDefault();
            inputRef.current?.click();
          }
        }}
        onDragOver={(e) => {
          e.preventDefault();
          if (!disabled) setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setIsDragging(false);
          if (!disabled) {
            handleFile(e.dataTransfer.files[0]);
          }
        }}
      >
        <input
          ref={inputRef}
          type="file"
          accept={ACCEPTED_IMAGE_TYPES.join(',')}
          className="sr-only"
          data-testid="file-input"
          disabled={disabled}
          onChange={(e) => {
            handleFile(e.target.files?.[0]);
            e.target.value = '';
          }}
        />
        {previewUrl && selectedFile ? (
          <div className="dropzone-preview">
            <img src={previewUrl} alt="Предпросмотр загруженного снимка" />
            <div className="dropzone-meta">
              <strong>{selectedFile.name}</strong>
              <span>{(selectedFile.size / (1024 * 1024)).toFixed(2)} МБ · Нажмите для замены</span>
            </div>
          </div>
        ) : (
          <div className="dropzone-empty">
            <p className="dropzone-main">Перетащите снимок сюда или нажмите для выбора</p>
            <p className="dropzone-hint">JPEG, PNG, WEBP · до 20 МБ</p>
          </div>
        )}
      </div>
      {error && (
        <p className="field-error" role="alert">
          {error}
        </p>
      )}
    </section>
  );
}
