import { createHash, timingSafeEqual } from "node:crypto";
import { cookies } from "next/headers";

// Cookie lưu sha256(mật khẩu + salt), không lưu mật khẩu thật
const COOKIE = "lmg_admin";
const token = () =>
  createHash("sha256")
    .update(`${process.env.ADMIN_PASSWORD || ""}|${process.env.HASH_SALT || ""}`)
    .digest("hex");

export const passwordConfigured = () => Boolean(process.env.ADMIN_PASSWORD);

export async function isAdmin() {
  if (!passwordConfigured()) return false;
  const got = (await cookies()).get(COOKIE)?.value || "";
  const want = token();
  return got.length === want.length && timingSafeEqual(Buffer.from(got), Buffer.from(want));
}

export async function setAdminCookie() {
  (await cookies()).set(COOKIE, token(), {
    httpOnly: true,
    secure: true,
    sameSite: "lax",
    path: "/",
    maxAge: 60 * 60 * 24 * 60, // 60 ngày
  });
}
