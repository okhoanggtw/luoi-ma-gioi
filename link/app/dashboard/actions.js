"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { isAdmin } from "@/lib/auth";
import { runDss } from "@/lib/dss";

export async function rerunDss() {
  if (!(await isAdmin())) redirect("/dashboard");
  const r = await runDss({ save: true });
  revalidatePath("/dashboard");
  redirect(r.enough ? "/dashboard?dss=ok" : `/dashboard?dss=few&used=${r.used}&need=${r.need}`);
}
