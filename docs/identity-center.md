# Identity Center federation

1. In Entra ID create an Enterprise Application for AWS IAM Identity Center and enable SCIM provisioning.
2. In Identity Center choose *External identity provider* and upload the Entra SAML metadata.
3. Map Entra groups to permission sets (ReadOnly, PowerUser, Admin) per OU. No IAM users exist in member accounts.
4. Keep one break-glass role excluded from SCP denies, protected by hardware MFA and alarmed on any use.
