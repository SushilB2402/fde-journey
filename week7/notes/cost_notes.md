# Azure Week 7 Cost Notes (`rg-fde-week7` in `uksouth`)

## Budget Alert & Free Account Guardrails
- **Monthly Budget Amount:** **£25.00** (set on the subscription, sized right next to the £14–£27/month full-month estimate so alerts trigger meaningfully; alerts configured at **50% actual**, **90% actual**, and **100% forecast**).
- **Important Alert Caveats:** A budget alert only sends email notifications—it does **not** automatically stop resources or spending—and billing/cost data can lag by many hours.
- **30-Day Free Account Credit & Expiry:** For the first 30 days (ending around **14 Jan 2027**, or earlier if exhausted), a **$200 credit** covers most eligible Azure services, **excluding Azure Marketplace items**. Beyond the free trial/free allowances, standard pay-as-you-go charges apply.

## Resource Estimates & Free Account Coverage
| Resource | Planned SKU / Tier | Est. Monthly Cost (Calculator) | Covered by Free Account? | Notes / Guardrails |
| --- | --- | --- | --- | --- |
| Container Registry | Basic (10 GiB included) | ~£4.00/mo (~$5.00/mo; ~$0.167/day) | No free tier; covered within first 30 days by $200 credit (non-Marketplace) | Bills daily while it exists, even when empty |
| Container Apps Environment | Consumption | ~£0–£3.00/mo (low dev traffic) | Yes within free allowances / $200 credit (first 30 days) | Keep dev traffic light; stays inside `rg-fde-week7` |
| Container App | Consumption (vCPU / GiB-sec) | ~£0–£3.00/mo (low dev traffic) | Yes: 180,000 vCPU-sec, 360,000 GiB-sec, and 2M requests/mo free allowance | Scale-to-zero/low traffic keeps usage within free tier |
| PostgreSQL Flexible Server | Burstable (`Standard_B1ms` + 32 GB storage) | ~£13.50/mo (`Standard_B1ms` ~$12.41/mo + 32 GB storage ~$3.68/mo in `uksouth`, checked 2026-12-15 on Azure Pricing Calculator) | **Yes (12 months):** up to 750 hrs/mo Burstable `B1ms` compute, 32 GB storage, and 32 GB backup storage (verified on `azure.microsoft.com/en-gb/products/postgresql` and Portal **Subscription → Free services**; subject to regional `B1ms` SKU capacity and single-server/no-HA limits) | Stopping pauses compute only—**storage (and backups) continue to bill**, and stopped servers auto-restart after 7 days |
| Log Analytics Workspace | Pay-As-You-Go (daily cap set in M1) | ~£0–£2.00/mo (with M1 daily cap) | Yes within free ingestion allowance / $200 credit (first 30 days) | Set daily cap in M1 to prevent runaway log volume |
| Application Insights | Workspace-based (Log Analytics) | ~£0–£2.00/mo (shared cap) | Yes within workspace free allowance / $200 credit (first 30 days) | Shares ingestion with Log Analytics workspace |
| Key Vault | Standard | ~£0–£1.00/mo (light operations) | Yes for minimal operations / $200 credit (first 30 days) | Store no secrets in Git |
| **Total (if running all month)** | **Mixed dev/test SKUs** | **~£17.50–£28.50/mo** (compare against **£25.00** budget) | **Mostly covered** in first 30 days via $200 credit & 12-month free allowances (Marketplace excluded) | Delete `rg-fde-week7` to stop all group resources at once |

## End-of-Week Cost Decision & Calendar Reminder
- **Scheduled Review / Cleanup Date:** **Sunday, 20 Dec 2026** (evening reminder set on calendar).
- **Decision:** Delete `rg-fde-week7` on **Sunday, 20 Dec 2026** using `az group delete --name rg-fde-week7 --yes --no-wait` unless keeping active work inside the £25.00 monthly budget.
- **Stop vs. Delete Rule:** Running `az postgres flexible-server stop` pauses compute, **but provisioned storage and backups still bill while stopped**, and Azure automatically restarts a stopped server after **7 days**—so delete `rg-fde-week7` rather than relying on `stop` for multi-day idle periods.

## Actual cost (checked 18 Dec 2026, 23:22)

- Source: Azure portal, Cost Management overview for the billing account.
- Billing period 01/12/2026 to 31/12/2026, pre-tax total so far: GBP 0.35. Amount due: GBP 0.00, "No payment needed".
- By product this month: Container Registry (Basic) GBP 0.35; two Azure Database for PostgreSQL lines at GBP 0.00 each. Container Apps and Log Analytics were not listed as charged.
- Billing data lags by 24 to 48 hours, so the last day or two are not fully included. The final figure will be a little higher.
- The pre-deployment estimate of GBP 17.50 to 28.50 a month assumed the stack ran all month. This stack ran for about 3 days, with scale to zero on the app and the daily log cap at 0.1 GB, and was then deleted.
- Not yet checked: whether the Cost analysis view can group by the `project` tag. Cost history stays after the resource group is deleted, so this can be checked later.
