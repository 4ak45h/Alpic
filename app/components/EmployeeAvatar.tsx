"use client";
import { FounderAvatar } from "./FounderAvatar";

type EmployeeIdentity = { id: string; name: string; color?: string } | undefined;
const OFFICIAL_LOGOS: Record<string, string> = {
  "EMP 001": "/assets/employee-logos/sun-emp-001.png",
  "EMP 003": "/assets/employee-logos/mercury-emp-003.png",
  "EMP 004": "/assets/employee-logos/venus-emp-004.png",
  "EMP 005": "/assets/employee-logos/earth-emp-005.png",
  "EMP 006": "/assets/employee-logos/mars-emp-006.png",
  "EMP 007": "/assets/employee-logos/jupiter-emp-007.png",
  "EMP 008": "/assets/employee-logos/saturn-emp-008.png",
};

/** Original employee artwork is never recolored, cropped, or replaced with generated art. */
export function EmployeeAvatar({ employee, size = 36, className = "", fallbackLabel }: {
  employee: EmployeeIdentity;
  size?: number;
  className?: string;
  fallbackLabel?: string;
}) {
  const logo = employee ? OFFICIAL_LOGOS[employee.id] : undefined;
  const label = employee?.name || fallbackLabel || "Company";
  const isReserved = employee?.id === "EMP 002";
  return <span
    className={`employee-avatar ${logo ? "has-logo" : "no-logo"} ${isReserved ? "reserved-avatar" : ""} ${className}`}
    style={{ width: size, height: size, "--avatar-size": `${size}px`, ...(employee?.color ? { "--avatar-color": employee.color } : {}) } as React.CSSProperties}
    title={employee ? `${employee.name} · ${employee.id}` : label}
    aria-label={employee ? `${employee.name}, ${employee.id}` : label}
  >
    {logo ? <img src={logo} alt={`${employee?.name} planetary emblem`} width={1024} height={1024} draggable={false} /> : isReserved ? null : <span>{employee?.name?.slice(0, 1) || fallbackLabel?.slice(0, 1) || "A"}</span>}
  </span>;
}

export function EmployeeAvatarById({ employeeId, employees, size = 30, fallbackLabel }: {
  employeeId: string;
  employees: EmployeeIdentity[];
  size?: number;
  fallbackLabel?: string;
}) {
  if (employeeId === "CEO") return <FounderAvatar size={size} />;
  return <EmployeeAvatar employee={employees.find((employee) => employee?.id === employeeId)} size={size} fallbackLabel={fallbackLabel || employeeId} />;
}
