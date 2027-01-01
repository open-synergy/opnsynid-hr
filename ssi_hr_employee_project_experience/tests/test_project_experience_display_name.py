# Copyright 2027 OpenSynergy Indonesia
# Copyright 2027 PT. Simetri Sinergi Indonesia
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo_yaml_test import YamlTransactionCase

from odoo.tests import tagged


@tagged("post_install", "-at_install")
class TestProjectExperienceDisplayName(YamlTransactionCase):
    """Cover the display name and name search of project experience."""

    def setUp(self):
        """Create an employee with one non-cancelled project assignment."""
        super().setUp()
        user = (
            self.env["res.users"]
            .with_context(no_reset_password=True)
            .create(
                {
                    "name": "Experience Name User",
                    "login": "experience_name_user",
                }
            )
        )
        employee = self.env["hr.employee"].create(
            {"name": "Experience Name Employee", "user_id": user.id}
        )
        self.project = self.env["project.project"].create(
            {"name": "Zephyrine Harbor Project"}
        )
        self.role = self.env["project.role"].create(
            {"name": "Quillon Surveyor Role", "code": "QSR325"}
        )
        self.assignment = self.env["project.assignment"].create(
            {
                "project_id": self.project.id,
                "role_id": self.role.id,
                "asignee_id": user.id,
                "date_assign": "2024-01-15",
                "date_start": "2024-01-15",
                "date_end": "2024-12-31",
            }
        )
        # The model is a SQL view: pending writes must reach the database.
        self.env["base"].flush()
        self.experience = self.env["hr.employee_project_experience"].search(
            [("assignment_id", "=", self.assignment.id)]
        )
        self.assertEqual(self.experience.employee_id, employee)

    def _search_ids(self, name):
        """Return the ids found by ``name_search`` for a text.

        :param name: Text to search for.
        :return: Ids of the matching records.
        :rtype: list
        """
        model = self.env["hr.employee_project_experience"]
        return [res[0] for res in model.name_search(name)]

    def test_name_get(self):
        """Check the display name built from project, role and assignment.

        Pure Python because of ``P1`` (``L-01``): ``action: call`` drops the
        return value of ``name_get``.
        """
        expected = "Zephyrine Harbor Project - %s (%s)" % (
            self.role.display_name,
            self.assignment.display_name,
        )
        self.assertEqual(self.experience.name_get(), [(self.experience.id, expected)])

    def test_name_search_match(self):
        """Find the row by a part of the project or role name.

        Pure Python because of ``P1`` (``L-01``): ``action: call`` drops the
        return value of ``name_search``.
        """
        self.assertIn(self.experience.id, self._search_ids("Zephyrine"))
        self.assertIn(self.experience.id, self._search_ids("Quillon"))

    def test_name_search_no_match(self):
        """Leave the row out when no name contains the searched text.

        Pure Python because of ``P1`` (``L-01``): ``action: call`` drops the
        return value of ``name_search``.
        """
        self.assertNotIn(self.experience.id, self._search_ids("Xylophonic Nowhere 325"))
