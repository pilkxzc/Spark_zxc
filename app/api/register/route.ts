import { NextRequest, NextResponse } from "next/server";

export async function POST(req: NextRequest) {
  // In a real app, you would handle registration with a database here
  // For demo, just return success
  const data = await req.json();
  if (!data.email || !data.password || !data.firstName || !data.lastName) {
    return NextResponse.json({ success: false, message: "Missing fields" }, { status: 400 });
  }
  // Simulate registration
  return NextResponse.json({ success: true, message: "Registered (demo, no DB)" });
} 