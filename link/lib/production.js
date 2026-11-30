import { db } from "@/lib/track";

const BUCKET = "lmg-production";

export function productionChannel() {
  return process.env.BUFFER_API_KEY && process.env.LMG_BUFFER_YOUTUBE_CHANNEL_ID?.trim();
}

export async function signProductionVideo(path, expiresIn) {
  const { data, error } = await db.storage.from(BUCKET).createSignedUrl(path, expiresIn);
  if (error || !data?.signedUrl) throw new Error("Không mở được video trong Supabase Storage.");
  return data.signedUrl;
}
