import { NextResponse, type NextRequest } from "next/server";

export function middleware(request: NextRequest) {
  const host = (request.headers.get("host") || "").toLowerCase();
  const { pathname } = request.nextUrl;

  if (
    host.startsWith("partner.") &&
    pathname === "/"
  ) {
    const url = request.nextUrl.clone();
    url.pathname = "/partner";
    return NextResponse.rewrite(url);
  }

  return NextResponse.next();
}

export const config = {
  matcher: ["/"],
};
