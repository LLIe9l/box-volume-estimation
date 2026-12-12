import { fireEvent, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import type { Detection, PredictResponse } from '../../api/types';
import { ExportButtons } from '../ExportButtons';
import { ParamsForm } from '../ParamsForm';
import { ResultsTable } from '../ResultsTable';
import { UploadZone } from '../UploadZone';

describe('UploadZone', () => {
  it('отклоняет неподдерживаемый тип файла и передаёт ошибку', () => {
    const onFileSelect = vi.fn();
    render(
      <UploadZone
        selectedFile={null}
        previewUrl={null}
        error={null}
        onFileSelect={onFileSelect}
      />,
    );

    const input = screen.getByTestId('file-input') as HTMLInputElement;
    const badFile = new File(['abc'], 'notes.txt', { type: 'text/plain' });
    fireEvent.change(input, { target: { files: [badFile] } });

    expect(onFileSelect).toHaveBeenCalledWith(null, expect.stringMatching(/формат/i));
  });

  it('принимает валидное изображение PNG', () => {
    const onFileSelect = vi.fn();
    render(
      <UploadZone
        selectedFile={null}
        previewUrl={null}
        error={null}
        onFileSelect={onFileSelect}
      />,
    );

    const input = screen.getByTestId('file-input') as HTMLInputElement;
    const okFile = new File([new Uint8Array(64)], 'box.png', { type: 'image/png' });
    fireEvent.change(input, { target: { files: [okFile] } });

    expect(onFileSelect).toHaveBeenCalledWith(okFile, null);
  });
});

describe('ParamsForm', () => {
  it('блокирует кнопку при отсутствии файла или некорректных числах', () => {
    const { rerender } = render(
      <ParamsForm
        heightCm="20"
        pxPerCm="10"
        confThreshold="0.25"
        hasFile={false}
        isLoading={false}
        onHeightChange={vi.fn()}
        onPxPerCmChange={vi.fn()}
        onConfThresholdChange={vi.fn()}
        onSubmit={vi.fn()}
      />,
    );

    expect(screen.getByRole('button', { name: /рассчитать объём/i })).toBeDisabled();

    rerender(
      <ParamsForm
        heightCm="0"
        pxPerCm="10"
        confThreshold="0.25"
        hasFile={true}
        isLoading={false}
        onHeightChange={vi.fn()}
        onPxPerCmChange={vi.fn()}
        onConfThresholdChange={vi.fn()}
        onSubmit={vi.fn()}
      />,
    );
    expect(screen.getByRole('button', { name: /рассчитать объём/i })).toBeDisabled();
    expect(screen.getByRole('alert')).toHaveTextContent(/больше 0/i);

    rerender(
      <ParamsForm
        heightCm="20"
        pxPerCm="10"
        confThreshold="0.25"
        hasFile={true}
        isLoading={false}
        onHeightChange={vi.fn()}
        onPxPerCmChange={vi.fn()}
        onConfThresholdChange={vi.fn()}
        onSubmit={vi.fn()}
      />,
    );
    expect(screen.getByRole('button', { name: /рассчитать объём/i })).toBeEnabled();
  });
});

describe('ResultsTable', () => {
  const detections: Detection[] = [
    {
      id: 1,
      class_name: 'box',
      confidence: 0.91,
      bbox: [120, 80, 420, 280],
      width_px: 300,
      length_px: 200,
      width_cm: 30,
      length_cm: 20,
      volume_cm3: 12000,
    },
    {
      id: 2,
      class_name: 'box',
      confidence: 0.84,
      bbox: [500, 300, 650, 400],
      width_px: 150,
      length_px: 100,
      width_cm: 15,
      length_cm: 10,
      volume_cm3: 3000,
    },
  ];

  it('сортирует строки по объёму и отображает суммарный объём', async () => {
    const user = userEvent.setup();
    render(
      <ResultsTable detections={detections} selectedId={null} onSelectDetection={vi.fn()} />,
    );

    expect(screen.getByText('15000.00 см³')).toBeInTheDocument();

    const volumeHeader = screen.getByRole('button', { name: /объём/i });
    await user.click(volumeHeader);

    const rows = screen.getAllByRole('row');
    // rows[0] — thead, rows[1] — первый tbody (после asc сортировки должен быть #2 с 3000)
    expect(rows[1]).toHaveTextContent('#2');
  });
});

describe('ExportButtons', () => {
  it('вызывает скачивание CSV и JSON с корректными параметрами', async () => {
    const user = userEvent.setup();
    const onDownload = vi.fn();
    const payload: PredictResponse = {
      image_width: 1280,
      image_height: 720,
      height_cm: 20,
      px_per_cm: 10,
      count: 1,
      detections: [
        {
          id: 1,
          class_name: 'box',
          confidence: 0.91,
          bbox: [120, 80, 420, 280],
          width_px: 300,
          length_px: 200,
          width_cm: 30,
          length_cm: 20,
          volume_cm3: 12000,
        },
      ],
    };

    render(<ExportButtons result={payload} onDownload={onDownload} />);

    await user.click(screen.getByRole('button', { name: /скачать csv/i }));
    expect(onDownload).toHaveBeenCalledWith(
      expect.stringContaining('12000.00'),
      expect.stringMatching(/^predictions_\d{8}_\d{6}\.csv$/),
      'text/csv;charset=utf-8;',
    );

    await user.click(screen.getByRole('button', { name: /скачать json/i }));
    expect(onDownload).toHaveBeenCalledWith(
      expect.stringContaining('"volume_cm3": 12000'),
      expect.stringMatching(/^predictions_\d{8}_\d{6}\.json$/),
      'application/json;charset=utf-8;',
    );
  });
});
