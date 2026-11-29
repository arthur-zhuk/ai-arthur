import { ImageResponse } from "next/og";

export const size = {
  width: 180,
  height: 180,
};

export const contentType = "image/png";

export default function AppleIcon() {
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          background: "#070809",
          border: "8px solid #d2ff00",
          color: "#f3f4ee",
          fontSize: 78,
          fontWeight: 800,
          letterSpacing: -4,
        }}
      >
        <span>A</span>
        <span style={{ color: "#d2ff00" }}>Z</span>
      </div>
    ),
    size,
  );
}
