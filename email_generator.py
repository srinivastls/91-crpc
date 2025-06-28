def generate_dot_email(profile):
    """Generate DOT email with dynamic mobile numbers"""
    mobile_numbers = profile.get('platform_info', {}).get('mobile_numbers', [])
    if not mobile_numbers:
        mobile_numbers = ["[No mobile numbers found]"]
    
    mobile_list = "\n".join([f"• {num}" for num in mobile_numbers])
    
    subject = "Request for Subscriber Details of Mobile Numbers Involved in WhatsApp-Based Online Scam"
    
    body = f"""\
Respected Sir/Madam,
I am writing to request subscriber information under Section 91 of the Criminal Procedure Code, 1973, in connection with an investigation into an online fraud involving cheating and cyber deception under Section 420 of the IPC and Section 66-D of the Information Technology Act.

During the course of the investigation, several mobile numbers were found to be associated with a fraudulent WhatsApp group promoting fake investment opportunities. These numbers appear to have played a role in orchestrating or facilitating the scam.

The mobile numbers identified are as follows:
{mobile_list}

To aid in the investigation and enable further legal action, I kindly request you to furnish the following subscriber details for each of the listed numbers:
●	SIM Holder Name
●	ID Proof submitted during activation
●	Registered Address
●	Date of Activation
●	Service Provider Name
●	SIM Retailer (including name and outlet address, if available)

This information is essential for identifying and tracing the individuals involved. I would be grateful if the requested data, along with relevant attested documents, could be provided at the earliest.

Thank you for your prompt attention and cooperation in this matter of public concern.

Warm regards,
{profile.get('investigation_metadata', {}).get('investigating_officer', 'Inspector of Police')}
{profile.get('investigation_metadata', {}).get('station_name', 'Cyber Crime Unit')}
Email: {profile.get('investigation_metadata', {}).get('contact_email', 'nodel.aihackathon@gmail.com')}
Phone: {profile.get('investigation_metadata', {}).get('contact_phone', '9999999999')}
"""
    return subject, body

def generate_bank_email(profile):
    """Generate Bank email with dynamic account details"""
    bank_accounts = profile.get('merchant_info', {}).get('bank_accounts', [])
    if not bank_accounts:
        account_list = "• [No bank accounts found]"
    else:
        account_lines = []
        for i, account in enumerate(bank_accounts, 1):
            account_lines.append(f"Account {i}:")
            account_lines.append(f"• Account Number: {account.get('account_number', 'N/A')}")
            account_lines.append(f"• Bank Name: {account.get('bank_name', 'N/A')}")
            account_lines.append(f"• IFSC Code: {account.get('ifsc_code', 'N/A')}")
            account_lines.append(f"• Branch: {account.get('branch', 'N/A')}")
            account_lines.append("")
        account_list = "\n".join(account_lines)
    
    subject = "Request for Account Holder Details and Transaction History – Suspected Involvement in Online Scam Activity (U/s 91 CrPC)"
    
    body = f"""\
Respected Sir/Madam,
This is to bring to your kind attention that during cyber surveillance and routine intelligence monitoring, a WhatsApp group has been identified that appears to be involved in a large-scale online investment fraud. The group lures unsuspecting individuals with deceptive investment opportunities and collects funds under false pretenses.

As part of the preliminary investigation, we have identified the following bank account(s) suspected to be used for receiving money from victims:

Suspected Beneficiary Account Details:
{account_list}

Request for Information under Section 91 CrPC:
You are kindly requested to provide the following details for each of the above-mentioned accounts:
1.	Account Holder's Full Name
2.	Father's Name
3.	Registered Address as per KYC
4.	Mobile Number linked to the account
5.	Email ID linked to the account (if available)
6.	Date of Account Opening
7.	Mode of Account Opening (Online/Offline)
8.	KYC Documents submitted (Photo ID & Address Proof)
9.	Last 10 transactions carried out from the account (credit/debit with date, amount, and counterparty details, if available)

This information is critical for verifying the identity and activities of the suspected individuals and proceeding with further legal action. We request your cooperation in treating this matter as urgent and furnishing the requested details along with attested supporting documents at the earliest.

Warm regards,
{profile.get('investigation_metadata', {}).get('investigating_officer', 'Inspector of Police')}
{profile.get('investigation_metadata', {}).get('station_name', 'Cyber Crime Unit')}
Email: {profile.get('investigation_metadata', {}).get('contact_email', 'nodel.aihackathon@gmail.com')}
Phone: {profile.get('investigation_metadata', {}).get('contact_phone', '9999999999')}
"""
    return subject, body

def generate_payment_email(profile):
    """Generate Payment Gateway email with dynamic merchant details"""
    payment_gateways = profile.get('merchant_info', {}).get('payment_gateways', [])
    merchant_ids = profile.get('merchant_info', {}).get('merchant_ids', [])
    
    # Combine both sources of merchant information
    merchant_details = []
    
    # Add from payment_gateways
    for gateway in payment_gateways:
        details = f"• Merchant ID: {gateway.get('merchant_id', 'N/A')}"
        if gateway.get('gateway_name'):
            details += f" (Gateway: {gateway.get('gateway_name')})"
        if gateway.get('upi_id'):
            details += f" | UPI ID: {gateway.get('upi_id')}"
        if gateway.get('payment_url'):
            details += f" | Payment URL: {gateway.get('payment_url')}"
        merchant_details.append(details)
    
    # Add standalone merchant IDs
    for mid in merchant_ids:
        if not any(gw.get('merchant_id') == mid for gw in payment_gateways):
            merchant_details.append(f"• Merchant ID: {mid}")
    
    if not merchant_details:
        merchant_list = "• [No merchant/payment details found]"
    else:
        merchant_list = "\n".join(merchant_details)
    
    subject = "Request for Merchant and Transaction Details – Suspected Online Scam Activity – U/s 91 CrPC"
    
    body = f"""\
Respected Sir/Madam,
This communication is issued under the authority of Section 91 of the Criminal Procedure Code (CrPC), 1973, in connection with a suspected case of online financial fraud currently under preliminary inquiry.

During our cyber surveillance and intelligence operations, it has come to light that fraudulent actors have been using your payment gateway services to receive funds from victims by posing as legitimate investment platforms or business schemes.

Suspected Merchant / Payment Details:
{merchant_list}

Information Requested:
Kindly provide the following details for the above-mentioned merchant/payment identifier(s):
●	Registered Merchant Name
●	Merchant Business Name / Description
●	Mobile Number and Email ID Registered
●	Date of Account Creation
●	Bank Account(s) Linked to the Merchant Account
●	KYC Documents Submitted

This information is essential for identifying the individuals or entities involved and for taking appropriate legal and financial action. We request you to treat this request as urgent and confidential, and kindly share the required details with the undersigned at the earliest.

Please feel free to contact us for any clarifications or to coordinate securely regarding the transmission of sensitive data.

Warm regards,
{profile.get('investigation_metadata', {}).get('investigating_officer', 'Inspector of Police')}
{profile.get('investigation_metadata', {}).get('station_name', 'Cyber Crime Unit')}
Email: {profile.get('investigation_metadata', {}).get('contact_email', 'nodel.aihackathon@gmail.com')}
Phone: {profile.get('investigation_metadata', {}).get('contact_phone', '9999999999')}
"""
    return subject, body

def generate_meta_email(profile):
    """Generate Meta email with dynamic mobile numbers and social accounts"""
    mobile_numbers = profile.get('platform_info', {}).get('mobile_numbers', [])
    social_accounts = profile.get('platform_info', {}).get('social_accounts', [])
    
    if not mobile_numbers:
        mobile_list = "• [No mobile numbers found]"
    else:
        mobile_list = "\n".join([f"• {num}" for num in mobile_numbers])
    
    # Add known social accounts information if available
    social_info = ""
    if social_accounts:
        social_info = "\n\n3. Known Associated Social Media Accounts:\n"
        for account in social_accounts:
            social_info += f"• Mobile: {account.get('mobile_number', 'N/A')} | "
            social_info += f"Platform: {account.get('platform', 'N/A')} | "
            if account.get('handle'):
                social_info += f"Handle: {account.get('handle')}"
            elif account.get('profile_url'):
                social_info += f"Profile: {account.get('profile_url')}"
            social_info += "\n"
    
    subject = "Request for Social Media Account Details and Login Metadata – Section 91 CrPC & 69(A) IT Act"
    
    body = f"""\
Respected Sir/Madam,
This is an official request under Section 91 of the Criminal Procedure Code, 1973, pertaining to an ongoing investigation into an online scam involving fraudulent activity on Meta platforms.

To aid the investigation, I request you to kindly provide the following information for the mobile numbers listed below:

1. Mobile Numbers Under Investigation:
{mobile_list}

2. Instagram and Facebook Account Linkages:
Please share all Instagram handles and Facebook profiles/pages linked to the above mobile numbers.
{social_info}
3. Account Access and Login Metadata:
For each account linked to the above numbers, kindly provide:
●	Platform (Instagram / Facebook)
●	Handle / Profile URL
●	Date of access or login
●	IP Address
●	Device Type (OS & Browser/App)
●	Login Location (City, State)

Please treat this request as urgent and confidential. The data may be shared securely with the undersigned via official communication channels.

Warm regards,
{profile.get('investigation_metadata', {}).get('investigating_officer', 'Inspector of Police')}
{profile.get('investigation_metadata', {}).get('station_name', 'Cyber Crime Unit')}
Email: {profile.get('investigation_metadata', {}).get('contact_email', 'nodel.aihackathon@gmail.com')}
Phone: {profile.get('investigation_metadata', {}).get('contact_phone', '9999999999')}
"""
    return subject, body
