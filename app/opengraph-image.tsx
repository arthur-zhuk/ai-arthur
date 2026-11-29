import { ImageResponse } from "next/og";
import { profileData } from "@/lib/profile-data";

export const alt = "Arthur Zhuk // Senior Software Engineer";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function OpenGraphImage() {
  const current = profileData.experience[0];
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          padding: "64px 76px",
          background: "#070809",
          borderTop: "10px solid #d2ff00",
          color: "#f3f4ee",
        }}
      >
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            fontSize: 22,
            letterSpacing: 3,
            color: "#848b90",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
            <div
              style={{
                display: "flex",
                padding: "6px 14px",
                background: "#d2ff00",
                color: "#070809",
                fontWeight: 800,
              }}
            >
              AZ-01
            </div>
            <span>{`${profileData.title.toUpperCase()} // ${current.company.toUpperCase()}`}</span>
          </div>
          <span style={{ color: "#00e5ff" }}>LIVE UPLINK</span>
        </div>

        <div style={{ display: "flex", flexDirection: "column" }}>
          <div
            style={{
              display: "flex",
              fontSize: 132,
              fontWeight: 800,
              lineHeight: 0.94,
              letterSpacing: -5,
            }}
          >
            CHAT WITH&nbsp;
            <span style={{ color: "#d2ff00" }}>ARTHUR.</span>
          </div>
          <div
            style={{
              display: "flex",
              marginTop: 28,
              fontSize: 36,
              lineHeight: 1.3,
              color: "#cfd3cc",
              maxWidth: 920,
            }}
          >
            Complex systems, human experiences. Skip the résumé scroll and ask directly.
          </div>
        </div>

        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            fontSize: 24,
            color: "#848b90",
            borderTop: "1px solid rgba(243,244,238,0.16)",
            paddingTop: 24,
          }}
        >
          <span>arthurzh.uk</span>
          <span style={{ color: "#d2ff00", fontWeight: 700 }}>AI ARTHUR // GEMINI HYDROGEN</span>
        </div>
      </div>
    ),
    size,
  );
}
