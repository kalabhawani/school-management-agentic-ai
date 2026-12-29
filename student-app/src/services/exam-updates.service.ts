import { EXAM_UPDATE_ENDPOINTS } from '@/constants/config';
import { studentApi } from '@/services/api';
import { catalogCacheService } from '@/services/catalog-cache.service';
import { tokenService } from '@/services/token.service';
import type { GovernmentExamUpdate } from '@/types/exam-update';

const SELECTED_STATE_KEY = 'exam-updates-selected-state';

export const examUpdatesService = {
  async getSelectedState(): Promise<string> {
    const saved = await catalogCacheService.read<string>(SELECTED_STATE_KEY);
    return saved?.data ?? 'Rajasthan';
  },

  async setSelectedState(state: string): Promise<void> {
    await catalogCacheService.write(SELECTED_STATE_KEY, {
      version: '1',
      data: state,
      savedAt: Date.now(),
    });
  },

  async getUpdates(state: string): Promise<GovernmentExamUpdate[]> {
    const token = await tokenService.getAccessToken();
    if (!token) {
      // studentApi may serve a response cache even when no live token is available;
      // this call still attempts the normal authenticated request when possible.
      return studentApi<GovernmentExamUpdate[]>(EXAM_UPDATE_ENDPOINTS.LIST(state));
    }
    return studentApi<GovernmentExamUpdate[]>(EXAM_UPDATE_ENDPOINTS.LIST(state), { token });
  },
};
