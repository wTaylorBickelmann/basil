import { db, Operation, OperationSource } from './db';
import { syncPush } from './api';

export class SyncService {
  private syncing = false;

  async sync(): Promise<void> {
    if (this.syncing) {
      console.log('Sync already in progress, skipping');
      return;
    }

    this.syncing = true;

    try {
      // Get sync state
      const syncState = await db.syncState.get('default');
      if (!syncState) {
        throw new Error('Sync state not initialized');
      }

      const lastAckTs = syncState.last_server_ack_ts;

      // Get operations to sync
      let opsToSync: Operation[];
      if (lastAckTs) {
        opsToSync = await db.oplog
          .where('ts')
          .above(lastAckTs)
          .toArray();
      } else {
        opsToSync = await db.oplog.toArray();
      }

      if (opsToSync.length === 0) {
        console.log('No operations to sync');
        return;
      }

      console.log(`Syncing ${opsToSync.length} operations`);

      // Send to server
      const response = await syncPush(opsToSync, syncState.device_id);

      // Update sync state
      await db.syncState.update('default', {
        last_server_ack_ts: response.ack_ts,
      });

      console.log('Sync completed successfully');
    } catch (error) {
      console.error('Sync failed:', error);
      throw error;
    } finally {
      this.syncing = false;
    }
  }

  setupSyncTriggers(): void {
    // Sync on visibility change
    document.addEventListener('visibilitychange', () => {
      if (!document.hidden) {
        this.sync().catch(console.error);
      }
    });

    // Sync on online
    window.addEventListener('online', () => {
      this.sync().catch(console.error);
    });

    // Initial sync
    if (navigator.onLine) {
      this.sync().catch(console.error);
    }
  }
}

export const syncService = new SyncService();
