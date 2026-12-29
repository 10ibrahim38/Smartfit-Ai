#!/bin/bash
# Run in AWS CloudShell: creates one server with a fixed IP address and starts SmartFit AI on it.
#   bash launch.sh [branch]
# Safe to run again: it reuses what it already created (everything is tagged or named "smartfit").
set -euo pipefail
export AWS_PAGER=""
BRANCH="${1:-main}"
TYPE=t3.small
TAGS='Tags=[{Key=Name,Value=smartfit}]'

VPC=$(aws ec2 describe-vpcs --filters Name=is-default,Values=true --query 'Vpcs[0].VpcId' --output text)
[ "$VPC" != None ] || { echo "STOPPED: this region has no default network."; exit 1; }

ID=$(aws ec2 describe-instances --filters Name=tag:Name,Values=smartfit Name=instance-state-name,Values=pending,running,stopping,stopped \
  --query 'Reservations[0].Instances[0].InstanceId' --output text)
if [ "$ID" != None ]; then echo "The server already exists: $ID"; exit 0; fi

# Firewall: only the website (ports 80 and 443). SSH is reachable only from inside the network.
SG=$(aws ec2 describe-security-groups --filters Name=group-name,Values=smartfit Name=vpc-id,Values="$VPC" --query 'SecurityGroups[0].GroupId' --output text)
if [ "$SG" = None ]; then
  SG=$(aws ec2 create-security-group --group-name smartfit --description "SmartFit AI website" --vpc-id "$VPC" --query GroupId --output text)
  for port in 80 443; do
    aws ec2 authorize-security-group-ingress --group-id "$SG" --protocol tcp --port $port --cidr 0.0.0.0/0 >/dev/null
  done
  aws ec2 authorize-security-group-ingress --group-id "$SG" --protocol tcp --port 22 --source-group "$SG" >/dev/null
fi

# Fixed address first, so the server knows its final web address when it starts.
ALLOC=$(aws ec2 describe-addresses --filters Name=tag:Name,Values=smartfit --query 'Addresses[0].AllocationId' --output text)
if [ "$ALLOC" = None ]; then
  ALLOC=$(aws ec2 allocate-address --domain vpc --tag-specifications "ResourceType=elastic-ip,$TAGS" --query AllocationId --output text)
fi
IP=$(aws ec2 describe-addresses --allocation-ids "$ALLOC" --query 'Addresses[0].PublicIp' --output text)

AMI=$(aws ssm get-parameter --name /aws/service/canonical/ubuntu/server/24.04/stable/current/amd64/hvm/ebs-gp3/ami-id --query Parameter.Value --output text)
cat > /tmp/smartfit-start.sh <<START
#!/bin/bash
# Wait until the fixed address is attached, then install.
for i in \$(seq 60); do
  T=\$(curl -s -X PUT http://169.254.169.254/latest/api/token -H 'X-aws-ec2-metadata-token-ttl-seconds: 60')
  [ "\$(curl -s http://169.254.169.254/latest/meta-data/public-ipv4 -H "X-aws-ec2-metadata-token: \$T")" = "$IP" ] && break
  sleep 5
done
curl -sf --retry 10 --retry-all-errors --retry-delay 5 https://raw.githubusercontent.com/10ibrahim38/Smartfit-Ai/$BRANCH/deploy/aws/setup.sh -o /root/setup.sh
bash /root/setup.sh $BRANCH
START

ID=$(aws ec2 run-instances --image-id "$AMI" --instance-type $TYPE --security-group-ids "$SG" --associate-public-ip-address \
  --block-device-mappings 'DeviceName=/dev/sda1,Ebs={VolumeSize=30,VolumeType=gp3,Encrypted=true}' \
  --metadata-options HttpTokens=required,HttpPutResponseHopLimit=1 \
  --user-data file:///tmp/smartfit-start.sh \
  --tag-specifications "ResourceType=instance,$TAGS" "ResourceType=volume,$TAGS" --query 'Instances[0].InstanceId' --output text)
echo "Server $ID created. Waiting for it to start..."
aws ec2 wait instance-running --instance-ids "$ID"
aws ec2 associate-address --instance-id "$ID" --allocation-id "$ALLOC" >/dev/null
echo "Installing now. The site will appear at: https://${IP//./-}.sslip.io"
