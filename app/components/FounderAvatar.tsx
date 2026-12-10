import Image from "next/image";

/** The founder's original portrait, reused anywhere the CEO is shown. */
export function FounderAvatar({ size = 32, className = "" }: { size?: number; className?: string }) {
  return <span
    className={`founder-avatar ${className}`}
    style={{ width: size, height: size }}
    title="Akash · Founder & CEO"
    role="img"
    aria-label="Akash, Founder and CEO"
  >
    <Image src="/assets/founder/akash-founder.png" alt="" width={size} height={size} sizes={`${size}px`} />
  </span>;
}
