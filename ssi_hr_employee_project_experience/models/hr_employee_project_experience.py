# Copyright 2023 OpenSynergy Indonesia
# Copyright 2023 PT. Simetri Sinergi Indonesia
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.osv import expression


class HrEmployeeProjectExprerience(models.Model):
    """
    Virtual (SQL view) model aggregating an employee's project assignment history.

    Builds a read-only, non-stored dataset from project.assignment records
    joined to hr.employee via the resource link. Used to display a summary
    of projects an employee has participated in.
    """

    _name = "hr.employee_project_experience"
    _description = "Employee Project Experience"
    _auto = False

    employee_id = fields.Many2one(
        string="Employee",
        comodel_name="hr.employee",
        readonly=True,
    )
    date_start = fields.Date(
        string="Date Start",
        readonly=True,
    )
    date_end = fields.Date(
        string="Date End",
        readonly=True,
    )
    role_id = fields.Many2one(
        string="Role",
        comodel_name="project.role",
        readonly=True,
    )
    project_id = fields.Many2one(
        string="Project",
        comodel_name="project.project",
        readonly=True,
    )
    partner_id = fields.Many2one(
        string="Partner",
        comodel_name="res.partner",
        readonly=True,
    )
    type_id = fields.Many2one(
        string="Type",
        comodel_name="project.type",
        readonly=True,
    )
    assignment_id = fields.Many2one(
        string="Assignment",
        comodel_name="project.assignment",
        readonly=True,
    )

    def name_get(self):
        """Display a row as ``<project> - <role> (<assignment>)``.

        A view row is one assignment, and the assignment number alone tells
        the user nothing, so the project and role lead the name.

        :return: List of ``(id, display name)`` tuples.
        :rtype: list
        """
        result = []
        for record in self:
            name = "%s - %s (%s)" % (
                record.project_id.display_name or "/",
                record.role_id.display_name or "/",
                record.assignment_id.display_name or "/",
            )
            result.append((record.id, name))
        return result

    @api.model
    def _name_search(
        self, name, args=None, operator="ilike", limit=100, name_get_uid=None
    ):
        """Search rows by project, role or assignment name.

        The model has no ``name`` field, so without this override typing in
        a many2one filters nothing. Empty and negative searches are left to
        the standard implementation.

        :param name: Text typed by the user.
        :param args: Extra search domain.
        :param operator: Search operator applied to the three names.
        :param limit: Maximum number of records returned.
        :param name_get_uid: User id used for the access rights check.
        :return: Ids of the matching records.
        """
        if not name or operator in expression.NEGATIVE_TERM_OPERATORS:
            return super()._name_search(
                name,
                args=args,
                operator=operator,
                limit=limit,
                name_get_uid=name_get_uid,
            )
        domain = [
            "|",
            "|",
            ("project_id.name", operator, name),
            ("role_id.name", operator, name),
            ("assignment_id.name", operator, name),
        ]
        return self._search(
            expression.AND([domain, args or []]),
            limit=limit,
            access_rights_uid=name_get_uid,
        )

    @property
    def _table_query(self):
        """Build the SQL query backing this view model.

        Concatenates the fragments from ``_select``, ``_from``, ``_join``
        and ``_where`` so extensions can override each part separately.

        :return: Complete SQL ``SELECT`` statement.
        :rtype: str
        """
        return "%s %s %s %s" % (
            self._select(),
            self._from(),
            self._join(),
            self._where(),
        )

    @api.model
    def _select(self):
        """Build the ``SELECT`` clause of the view query.

        Extension point for adding columns to the view.

        :return: SQL fragment with the selected columns.
        :rtype: str
        """
        select_str = """
        SELECT
            row_number() OVER() as id,
            d.id AS employee_id,
            a.date_start AS date_start,
            a.date_end AS date_end,
            a.role_id AS role_id,
            b.id AS project_id,
            b.partner_id AS partner_id,
            b.type_id AS type_id,
            a.id as assignment_id
        """
        return select_str

    @api.model
    def _from(self):
        """Build the ``FROM`` clause of the view query.

        Extension point for changing the base table.

        :return: SQL fragment with the base table.
        :rtype: str
        """
        from_str = """
        FROM project_assignment AS a
        """
        return from_str

    @api.model
    def _join(self):
        """Build the ``JOIN`` clauses of the view query.

        Links assignments to projects, resources and employees.

        :return: SQL fragment with the joined tables.
        :rtype: str
        """
        join_str = """
        JOIN project_project AS b ON
            a.project_id=b.id
        JOIN resource_resource AS c ON
            a.asignee_id = c.user_id
        JOIN hr_employee AS d ON
            c.id = d.resource_id
        """
        return join_str

    @api.model
    def _where(self):
        """Build the ``WHERE`` clause of the view query.

        Excludes cancelled and rejected project assignments.

        :return: SQL fragment with the row filter.
        :rtype: str
        """
        where_str = """
        WHERE a.state NOT IN ('cancel', 'reject')
        """
        return where_str
