import "./globals.css";

export const metadata = {
  title: "Lười Mà Giỏi – Link sản phẩm",
  description: "Nhập mã số trong video để xem sản phẩm",
  robots: { index: false },
};

export const viewport = { width: "device-width", initialScale: 1 };

export default function RootLayout({ children }) {
  return (
    <html lang="vi">
      <body>
        <main>{children}</main>
        <footer>Có link tiếp thị liên kết: mình nhận hoa hồng nhỏ nếu bạn mua, giá không đổi.</footer>
      </body>
    </html>
  );
}
