import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { User } from '../types';

const mocks = vi.hoisted(() => ({
  patch: vi.fn(),
  updateUser: vi.fn(),
  toast: vi.fn(),
}));

const currentUser: User = {
  id: 7,
  email: 'dev@devflow.test',
  first_name: 'Dev',
  last_name: 'Flow',
  avatar: null,
  bio: '',
  language: 'pt-BR',
  timezone: 'America/Cuiaba',
  theme: 'system',
  pending_workspace_approval: false,
};

vi.mock('../features/auth/AuthContext', () => ({
  useAuth: () => ({ user: currentUser, updateUser: mocks.updateUser }),
}));
vi.mock('../components/Toast', () => ({ useToast: () => mocks.toast }));
vi.mock('../services/api', () => ({
  api: { patch: mocks.patch },
  getApiErrorDetails: (error: { message?: string }, fallback: string) => ({
    message: error.message || fallback,
    fields: {},
  }),
}));

import { ProfilePage } from './Settings';

describe('profile save flow', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.stubGlobal('URL', {
      ...URL,
      createObjectURL: vi.fn(() => 'blob:avatar-preview'),
      revokeObjectURL: vi.fn(),
    });
  });

  it('sends avatar as FormData and updates the profile from the PATCH response', async () => {
    const updated = { ...currentUser, avatar: 'https://cdn.test/avatar.png' };
    mocks.patch.mockResolvedValueOnce({ data: updated });
    render(<ProfilePage />);
    const image = new File(['valid-image'], 'avatar.png', { type: 'image/png' });

    await userEvent.upload(screen.getByLabelText('Foto de perfil'), image);
    await userEvent.click(screen.getByRole('button', { name: 'Salvar alterações' }));

    await waitFor(() => expect(mocks.patch).toHaveBeenCalledTimes(1));
    const body = mocks.patch.mock.calls[0][1] as FormData;
    expect(mocks.patch).toHaveBeenCalledWith('/auth/me/', expect.any(FormData));
    expect(body.get('avatar')).toBe(image);
    expect(mocks.updateUser).toHaveBeenCalledWith(updated);
  });

  it('blocks repeated submits and keeps the preview when the upload fails', async () => {
    localStorage.setItem('access', 'valid-access-token');
    localStorage.setItem('refresh', 'valid-refresh-token');
    let reject!: (reason: unknown) => void;
    mocks.patch.mockReturnValueOnce(
      new Promise((_resolve, rejectPromise) => (reject = rejectPromise)),
    );
    render(<ProfilePage />);
    const input = screen.getByLabelText('Foto de perfil');
    fireEvent.change(input, {
      target: { files: [new File(['valid-image'], 'avatar.png', { type: 'image/png' })] },
    });

    await userEvent.click(screen.getByRole('button', { name: 'Salvar alterações' }));
    expect(await screen.findByRole('button', { name: 'Salvando…' })).toBeDisabled();
    expect(screen.getByRole('img')).toHaveAttribute('src', 'blob:avatar-preview');

    reject(new Error('Não foi possível armazenar a imagem.'));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Não foi possível armazenar a imagem.',
    );
    expect(screen.getByRole('img')).toHaveAttribute('src', 'blob:avatar-preview');
    expect(mocks.updateUser).not.toHaveBeenCalled();
    expect(localStorage.getItem('access')).toBe('valid-access-token');
    expect(localStorage.getItem('refresh')).toBe('valid-refresh-token');
  });
});
