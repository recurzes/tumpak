"""invoice_metrics view: the four headline numbers per tenant

Revision ID: 0008
Revises: 0007

Definitions (decision log, stage 12):
- invoice_count: every invoice except duplicates, which are the same invoice sent twice.
  Failed and still-in-progress invoices count, so a rate never looks better by leaving them out.
- straight_through_rate: share of those approved by the system, with no person deciding.
- exception_rate: share that reached the exception queue at any point, whatever happened next.
- avg_cost_usd: all LLM spend, retries and duplicates included, over invoice_count.
  NULL when no call was priced.
- avg_hours_to_approval: from the invoice reaching us (source_documents.received_at) to its
  approval, system or human, over approved invoices. Not the goods receipt.
"""

from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE VIEW invoice_metrics AS
        WITH flags AS (
            SELECT
                i.tenant_id,
                EXISTS (
                    SELECT 1 FROM decisions d
                    WHERE d.invoice_id = i.id
                      AND d.action = 'approve'
                      AND d.decided_by_user_id IS NULL
                ) AS straight_through,
                EXISTS (
                    SELECT 1 FROM audit_log a
                    WHERE a.invoice_id = i.id
                      AND a.action = 'status_changed'
                      AND a.after ->> 'status' = 'exception'
                ) AS reached_exception
            FROM invoices i
            WHERE i.status <> 'duplicate'
        ),
        counts AS (
            SELECT
                tenant_id,
                count(*) AS invoice_count,
                count(*) FILTER (WHERE straight_through) AS straight_through_count,
                count(*) FILTER (WHERE reached_exception) AS exception_count
            FROM flags
            GROUP BY tenant_id
        ),
        spend AS (
            SELECT tenant_id, sum(cost_usd) AS llm_cost_usd
            FROM llm_calls
            GROUP BY tenant_id
        ),
        approvals AS (
            SELECT
                d.tenant_id,
                avg(extract(epoch FROM d.created_at - s.received_at)) / 3600
                    AS avg_hours_to_approval
            FROM decisions d
            JOIN invoices i ON i.id = d.invoice_id
            JOIN source_documents s ON s.id = i.source_document_id
            WHERE d.action = 'approve'
            GROUP BY d.tenant_id
        )
        SELECT
            c.tenant_id,
            c.invoice_count,
            c.straight_through_count,
            c.exception_count,
            c.straight_through_count::numeric / c.invoice_count AS straight_through_rate,
            c.exception_count::numeric / c.invoice_count AS exception_rate,
            sp.llm_cost_usd / c.invoice_count AS avg_cost_usd,
            a.avg_hours_to_approval
        FROM counts c
        LEFT JOIN spend sp USING (tenant_id)
        LEFT JOIN approvals a USING (tenant_id)
        """
    )


def downgrade() -> None:
    op.execute("DROP VIEW invoice_metrics")
