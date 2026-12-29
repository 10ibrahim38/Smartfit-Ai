# SmartFit AI on AWS

One EC2 server (`t3.small`, Ubuntu 24.04) runs everything in Docker: Caddy (HTTPS), the app, the measurement service and PostgreSQL. Only the website is open to the internet.

## First deployment

1. Open **CloudShell** in the AWS console, in the region you want.
2. Run:

   ```bash
   curl -sfO https://raw.githubusercontent.com/10ibrahim38/Smartfit-Ai/main/deploy/aws/launch.sh && bash launch.sh
   ```

3. It prints the web address. The first installation builds the app on the server, so the site appears some minutes later.

## Firebase sign-in

1. In Firebase: turn on Email/Password sign-in, register a web app, and add the site's address (without `https://`) under **Authentication → Settings → Authorized domains**.
2. On the server: `sudo bash /opt/smartfit/deploy/aws/firebase.sh <projectId> <apiKey> <authDomain> <appId>`

## Update to the latest code

On the server: `sudo bash /opt/smartfit/deploy/aws/setup.sh main`. The database is kept.

## Good to know

- The database password is created on the server and stays in `/opt/smartfit/deploy/aws/.env`.
- The database lives on the server's disk. Terminating the server deletes it.
- Stop the server in EC2 when it is not needed to save credit. The address stays the same; the disk and the address still use a little credit.
