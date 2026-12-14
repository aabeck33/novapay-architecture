---
name: draw-and-price
description: How to discover an AWS architecture from the account (read only), draw it as code with real AWS icons (PNG + editable draw.io), mark the risks in red, and price each piece from the AWS Price List. Use for any "how does NovaPay work?", diagram, or "what does it cost?" request.
---

# Discover, draw, price

Everything here is **read only**. The guard blocks any AWS command that is not describe, list, get, lookup, sts or
pricing.

## 1. Discover: follow the money

Start where a customer starts and follow a payment until it is stored. Write down each piece as you find it.

```bash
aws sts get-caller-identity --query '[Account,Arn]' --output text
# What the platform stack built, and its outputs (the app address, links)
aws cloudformation describe-stacks --stack-name novapay --query 'Stacks[0].Outputs' --output table
aws cloudformation list-stack-resources --stack-name novapay \
  --query 'StackResourceSummaries[].[ResourceType,PhysicalResourceId]' --output table
# Everything tagged NovaPay (including things NOT in the stack)
aws resourcegroupstaggingapi get-resources --tag-filters Key=project,Values=novapay \
  --query 'ResourceTagMappingList[].ResourceARN' --output text | tr '\t' '\n'
```

Then look closer at each kind of piece (all read-only):
```bash
aws cloudfront list-distributions --query 'DistributionList.Items[].[DomainName,Origins.Items[].DomainName]'
aws apigatewayv2 get-apis
aws lambda list-functions --query 'Functions[?starts_with(FunctionName, `novapay`)].[FunctionName,Runtime,MemorySize]' --output table
aws dynamodb list-tables
aws events list-rules --event-bus-name novapay
aws scheduler list-schedules
aws ec2 describe-instances --query 'Reservations[].Instances[].[InstanceId,InstanceType,State.Name,Tags[?Key==`Name`]|[0].Value]' --output table
aws ec2 describe-security-groups --query 'SecurityGroups[].[GroupName,IpPermissions[].FromPort]'
aws ec2 describe-volumes --query 'Volumes[].[VolumeId,Size,State]' --output table
aws cloudwatch describe-alarms --query 'MetricAlarms[].[AlarmName,StateValue]' --output table
aws s3 ls
```
For a server you cannot log into (your team only reads), its tags, its security group, its alarms and the
`/status` page of the app tell you a lot. The `GET /api/status` and `GET /api/payouts` endpoints of the app (open
them in the browser or with `curl`) show what the app itself knows: for example, which server runs the payouts.

For each piece answer: **What is it? Why is it here? What calls it? What does it call? What if it dies?**

## 2. Draw it as code

Diagrams as code are text files that turn into pictures, so they can be reviewed and redrawn like code.

**First check if this computer can draw real AWS icons.** The `diagrams` Python library needs the Graphviz `dot`
program. This repo's `setup.sh` installs it (and Pillow) in your home folder, `~/.local`, with no admin rights; it
printed `Diagram tools: ready`. Check it from this session:
```bash
dot -V
```

**If `dot -V` works: the `diagrams` library** (real AWS icons, PNG output):
```bash
python3 -m pip install --user diagrams || python3 -m pip install --user --break-system-packages diagrams
```
(The second form is for this computer's Python, which refuses plain `--user` installs; both only touch your home folder.)
```python
# architecture/diagram.py  ->  python3 architecture/diagram.py  ->  architecture/novapay.png
from diagrams import Diagram, Cluster, Edge
from diagrams.aws.network import CloudFront, APIGateway
from diagrams.aws.compute import Lambda, EC2
from diagrams.aws.database import Dynamodb
from diagrams.aws.storage import S3

with Diagram("NovaPay", filename="architecture/novapay", show=False, direction="LR"):
    web = CloudFront("website")
    # ...one node per piece you DISCOVERED, connected the way a payment flows
    # risks: Edge(color="red") and a red label, e.g. EC2("old server\n(single point of failure)")
```

**If `dot` is still missing** (run `bash setup.sh` again first; it says what failed in
`~/.local/share/novapay-diagram-tools.log`): **Mermaid.** Write the diagram in `architecture/diagram.md` as a ` ```mermaid ` block
(`flowchart LR`, a red `classDef risk` for the risks, a legend). GitHub shows it as a picture with no tools. For the
PNG, render it with:
```bash
npx -y @mermaid-js/mermaid-cli -i architecture/diagram.md -o architecture/novapay.png
```
(For a `.md` input, mermaid-cli writes one image per diagram block, e.g. `novapay-1.png`.) If that also fails in
this computer, the Mermaid diagram on GitHub is enough: say so in `ARCHITECTURE.md`.

**The editable copy:** also write `architecture/novapay.drawio` (draw.io XML) so a human can move boxes around.
draw.io has the AWS icons built in (shape names start with `mxgraph.aws4.`); keep it simple: one box per piece,
arrows for calls, red stroke for risks.

Rules for the picture:
- Only boxes you discovered. Each one labelled in plain words ("payments table", not just a resource id).
- Arrows in the direction of the call, following one payment.
- **Risks in red**, each with a short label. Add a legend.

## 3. Price it

From the **AWS Price List**, region `us-east-1`. Example, a small server per hour:
```bash
aws pricing get-products --region us-east-1 --service-code AmazonEC2 --max-results 1 \
  --filters Type=TERM_MATCH,Field=instanceType,Value=t4g.micro \
            Type=TERM_MATCH,Field=location,Value="US East (N. Virginia)" \
            Type=TERM_MATCH,Field=operatingSystem,Value=Linux \
            Type=TERM_MATCH,Field=tenancy,Value=Shared \
            Type=TERM_MATCH,Field=preInstalledSw,Value=NA \
            Type=TERM_MATCH,Field=capacitystatus,Value=Used \
  --query 'PriceList[0]' --output text > /tmp/price.json
grep -o '"USD": "[0-9.]*"' /tmp/price.json
```
Other service codes: `AmazonEC2` (servers, disks, public IPv4), `AWSLambda`, `AmazonDynamoDB`, `AmazonS3`,
`AmazonCloudFront`, `AmazonApiGateway`, `AmazonCloudWatch`. `aws pricing describe-services --region us-east-1`
lists them all.

The price table (`architecture/PRICES.md`):

| Piece | What drives the cost | Unit price | Assumption | $/month |
|---|---|---|---|---|

- Show the math (unit price x quantity x hours). A server that runs only part of the day costs only those hours.
- Serverless pieces at very low traffic: about $0. Say why (you pay per use).
- What was really spent: `aws ce get-cost-and-usage` (each call costs one cent; if access is denied, say so and use
  the Price List only). `novapay status` shows today's cost.
- End with one sentence: which piece costs the most, and why.

## 4. Explain it for the CTO

`architecture/ARCHITECTURE.md`, one page: how a payment flows (5-6 plain steps), the picture, what it costs, the
risks in red with what each would cost NovaPay if it happened, and what you recommend looking at first.
