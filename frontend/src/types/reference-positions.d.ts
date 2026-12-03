declare module "*reference-positions.mjs" {
  interface VectorKm {x_km: number; y_km: number; z_km: number}
  interface ReferenceState {
    epoch_utc: string; reference_frame: string; origin_body: string;
    position_km: VectorKm; units: {distance: string};
  }
  interface ReferenceObject {
    object_id: string;
    state_vector: ReferenceState;
    display_position_km?: VectorKm | null;
    reference_parent?: {object_id: string; state_vector: ReferenceState} | null;
  }
  export function isFixedReference(object: {reference_parent?: unknown}): boolean;
  export function placeReferenceObjects<T extends ReferenceObject>(objects: T[]): T[];
  export function referenceOffsetKm(snapshot: ReferenceObject, parentId: string,
    snapshotParent?: {state_vector: ReferenceState}): VectorKm | null;
}
