"""Keep every official employee ID bound to its original, named logo asset."""
import re
import struct
import hashlib
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
COMPONENT=(ROOT/"app/components/EmployeeAvatar.tsx").read_text(encoding="utf-8")
PAGE=(ROOT/"app/page.tsx").read_text(encoding="utf-8")
EXPECTED={
    "EMP 001":"sun-emp-001.png",
    "EMP 003":"mercury-emp-003.png",
    "EMP 004":"venus-emp-004.png",
    "EMP 005":"earth-emp-005.png",
    "EMP 006":"mars-emp-006.png",
    "EMP 007":"jupiter-emp-007.png",
    "EMP 008":"saturn-emp-008.png",
}

class EmployeeAssetTests(unittest.TestCase):
    def test_official_mapping_is_complete_and_reserved_slot_has_no_logo(self):
        mapping=dict(re.findall(r'"(EMP \d{3})":\s*"/assets/employee-logos/([^\"]+)"',COMPONENT))
        self.assertEqual(mapping,EXPECTED)
        self.assertNotIn("EMP 002",mapping)

    def test_each_original_is_a_full_resolution_png(self):
        for employee_id,filename in EXPECTED.items():
            with self.subTest(employee=employee_id):
                path=ROOT/"public/assets/employee-logos"/filename
                data=path.read_bytes()
                self.assertEqual(data[:8],b"\x89PNG\r\n\x1a\n")
                self.assertEqual(struct.unpack(">II",data[16:24]),(1024,1024))

    def test_extracted_emp_logo_files_are_the_same_official_originals(self):
        source_names={
            "EMP 001":"emp001_sun.png", "EMP 003":"emp003_mercury.png",
            "EMP 004":"emp004_venus.png", "EMP 005":"emp005_earth.png",
            "EMP 006":"emp006_mars.png", "EMP 007":"emp007_jupiter.png",
            "EMP 008":"emp008_saturn.png",
        }
        for employee_id, filename in source_names.items():
            with self.subTest(employee=employee_id):
                original=(ROOT/"emp_logo"/filename).read_bytes()
                served=(ROOT/"public/assets/employee-logos"/EXPECTED[employee_id]).read_bytes()
                self.assertEqual(hashlib.sha256(original).digest(),hashlib.sha256(served).digest())
        self.assertEqual(set(source_names),set(EXPECTED))

    def test_shared_avatar_component_is_used_across_employee_surfaces(self):
        for usage in (
            "<EmployeeAvatar employee={e}",
            "<EmployeeAvatar employee={employee}",
            "employeeId={a.actor}",
            "employeeId={row.employee_id}",
            "employeeId={m.sender}",
            "employeeId={m.recipient}",
            "employeeId={m.employee_id}",
            "employeeId={t.assigned_to}",
        ):
            with self.subTest(usage=usage): self.assertIn(usage,PAGE)

if __name__=="__main__": unittest.main()
