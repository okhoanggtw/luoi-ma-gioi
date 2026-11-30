import { passwordConfigured } from "@/lib/auth";
import { login } from "./actions";

export default function LoginForm({ next }) {
  if (!passwordConfigured()) {
    return <p className="muted">Chưa đặt ADMIN_PASSWORD trên Vercel.</p>;
  }
  return (
    <form action={login}>
      <input type="hidden" name="next" value={next} />
      <input type="password" name="password" placeholder="Mật khẩu" aria-label="Mật khẩu" required />
      <button>Vào</button>
    </form>
  );
}
