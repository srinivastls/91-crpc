def generate_dot_email(profile):
    """Generate DOT email with dynamic mobile numbers"""
    # Extract mobile numbers from the new scammer_profile structure
    mobile_numbers = []
    
    # Handle both array format and single object format
    scammer_profiles = profile if isinstance(profile, list) else profile.get('scammer_profile', [])
    
    for prof in scammer_profiles:
        if isinstance(prof, dict) and 'scammer_profile' in prof:
            prof = prof['scammer_profile']
        
        phone = prof.get('telecom', {}).get('primary_phone', {}).get('phone_number')
        if phone:
            mobile_numbers.append(phone)
        
        # Also check multisim_check for additional numbers
        multisim = prof.get('telecom', {}).get('multisim_check', [])
        for sim in multisim:
            phone = sim.get('phone_number')
            if phone and phone not in mobile_numbers:
                mobile_numbers.append(phone)
    
    if not mobile_numbers:
        mobile_numbers = ["[No mobile numbers found]"]

    mobile_list = "\n".join([f"• {num}" for num in mobile_numbers])

    # Get investigation metadata - check multiple possible locations
    investigation_metadata = {}
    if isinstance(profile, list) and len(profile) > 0:
        # Try to get from first profile's additional_info
        first_profile = profile[0]
        if isinstance(first_profile, dict) and 'scammer_profile' in first_profile:
            investigation_metadata = first_profile['scammer_profile'].get('additional_info', {})
    elif isinstance(profile, dict):
        investigation_metadata = profile.get('investigation_metadata', {})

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
●	Porting Information (if applicable)
●	IMEI Number (if available)
●   Multiple SIMs linked to the same ID proof

This information is essential for identifying and tracing the individuals involved. I would be grateful if the requested data, along with relevant attested documents, could be provided at the earliest.

Thank you for your prompt attention and cooperation in this matter of public concern.

Warm regards,
{investigation_metadata.get('investigation_officer', 'Inspector of Police')}
{investigation_metadata.get('station_name', 'Cyber Crime Unit')}
Email: {investigation_metadata.get('contact_email', 'nodel.aihackathon@gmail.com')}
Phone: {investigation_metadata.get('contact_phone', '9999999999')}
"""
    return subject, body

def generate_bank_email(profile):
    """Generate Bank email with dynamic account details"""
    bank_accounts = []
    
    # Handle both array format and single object format
    scammer_profiles = profile if isinstance(profile, list) else profile.get('scammer_profile', [])
    
    for prof in scammer_profiles:
        if isinstance(prof, dict) and 'scammer_profile' in prof:
            prof = prof['scammer_profile']
        
        primary_account = prof.get('banking', {}).get('primary_account', {})
        if primary_account and any(primary_account.values()):  # Check if account has any data
            bank_accounts.append(primary_account)
        
        # Also check cross_linked_accounts
        cross_linked = prof.get('banking', {}).get('cross_linked_accounts', [])
        for account in cross_linked:
            if account and any(account.values()):
                bank_accounts.append(account)
    
    if not bank_accounts:
        account_list = "• [No bank accounts found]"
    else:
        account_lines = []
        for i, account in enumerate(bank_accounts, 1):
            account_lines.append(f"Account {i}:")
            account_lines.append(f"• Account Number: {account.get('account_number', 'N/A')}")
            account_lines.append(f"• Bank Name: {account.get('kyc_bank', account.get('bank_name', 'N/A'))}")
            account_lines.append(f"• IFSC Code: {account.get('ifsc', 'N/A')}")
            
            # Handle branch details
            branch_details = account.get('branch_details', {})
            if isinstance(branch_details, dict):
                branch_name = branch_details.get('name', 'N/A')
            else:
                branch_name = str(branch_details) if branch_details else 'N/A'
            account_lines.append(f"• Branch: {branch_name}")
            account_lines.append("")
        account_list = "\n".join(account_lines)
    
    # Get investigation metadata
    investigation_metadata = {}
    if isinstance(profile, list) and len(profile) > 0:
        first_profile = profile[0]
        if isinstance(first_profile, dict) and 'scammer_profile' in first_profile:
            investigation_metadata = first_profile['scammer_profile'].get('additional_info', {})
    elif isinstance(profile, dict):
        investigation_metadata = profile.get('investigation_metadata', {})
    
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
9.	Linked Profiles (if any)
10. IFSC Code and Branch Details
11. Freezing Status of other accounts or same account linked to the same KYC
12. Last 10 transactions carried out from the account (credit/debit with date, amount, and counterparty details, if available)

This information is critical for verifying the identity and activities of the suspected individuals and proceeding with further legal action. We request your cooperation in treating this matter as urgent and furnishing the requested details along with attested supporting documents at the earliest.

Warm regards,
{investigation_metadata.get('investigation_officer', 'Inspector of Police')}
{investigation_metadata.get('station_name', 'Cyber Crime Unit')}
Email: {investigation_metadata.get('contact_email', 'nodel.aihackathon@gmail.com')}
Phone: {investigation_metadata.get('contact_phone', '9999999999')}
"""
    return subject, body

def generate_payment_email(profile):
    """Generate Payment Gateway email with dynamic merchant details"""
    payment_gateways = []
    
    # Handle both array format and single object format
    scammer_profiles = profile if isinstance(profile, list) else profile.get('scammer_profile', [])
    
    for prof in scammer_profiles:
        if isinstance(prof, dict) and 'scammer_profile' in prof:
            prof = prof['scammer_profile']
        
        # Get primary merchant UPI
        primary_merchant = prof.get('upi_merchant', {}).get('primary_merchant', {})
        if primary_merchant.get('upi_id'):
            payment_gateways.append(primary_merchant.get('upi_id'))
        
        # Get multiple UPI services
        multiple_upi = prof.get('upi_merchant', {}).get('multiple_upi_services', [])
        for upi_service in multiple_upi:
            if upi_service.get('upi_id'):
                payment_gateways.append(upi_service.get('upi_id'))
    
    if not payment_gateways:
        merchant_list = "• [No merchant/payment details found]"
    else:
        merchant_list = "\n".join([f"• UPI ID: {upi_id}" for upi_id in payment_gateways])
    
    # Get investigation metadata
    investigation_metadata = {}
    if isinstance(profile, list) and len(profile) > 0:
        first_profile = profile[0]
        if isinstance(first_profile, dict) and 'scammer_profile' in first_profile:
            investigation_metadata = first_profile['scammer_profile'].get('additional_info', {})
    elif isinstance(profile, dict):
        investigation_metadata = profile.get('investigation_metadata', {})
    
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
●	Multiple UPI Services Linked

This information is essential for identifying the individuals or entities involved and for taking appropriate legal and financial action. We request you to treat this request as urgent and confidential, and kindly share the required details with the undersigned at the earliest.

Please feel free to contact us for any clarifications or to coordinate securely regarding the transmission of sensitive data.

Warm regards,
{investigation_metadata.get('investigation_officer', 'Inspector of Police')}
{investigation_metadata.get('station_name', 'Cyber Crime Unit')}
Email: {investigation_metadata.get('contact_email', 'nodel.aihackathon@gmail.com')}
Phone: {investigation_metadata.get('contact_phone', '9999999999')}
"""
    return subject, body

def generate_meta_email(profile):
    """Generate Meta email with dynamic mobile numbers and social accounts"""
    mobile_numbers = []
    
    # Handle both array format and single object format
    scammer_profiles = profile if isinstance(profile, list) else profile.get('scammer_profile', [])
    
    for prof in scammer_profiles:
        if isinstance(prof, dict) and 'scammer_profile' in prof:
            prof = prof['scammer_profile']
        
        # Get phone number from meta platforms
        meta_phone = prof.get('social_media', {}).get('meta_platforms', {}).get('phone_number')
        if meta_phone:
            mobile_numbers.append(meta_phone)
        
        # Also get phone from telecom as backup
        telecom_phone = prof.get('telecom', {}).get('primary_phone', {}).get('phone_number')
        if telecom_phone and telecom_phone not in mobile_numbers:
            mobile_numbers.append(telecom_phone)
    
    if not mobile_numbers:
        mobile_list = "• [No mobile numbers found]"
    else:
        mobile_list = "\n".join([f"• {num}" for num in mobile_numbers])
    
    # Get investigation metadata
    investigation_metadata = {}
    if isinstance(profile, list) and len(profile) > 0:
        first_profile = profile[0]
        if isinstance(first_profile, dict) and 'scammer_profile' in first_profile:
            investigation_metadata = first_profile['scammer_profile'].get('additional_info', {})
    elif isinstance(profile, dict):
        investigation_metadata = profile.get('investigation_metadata', {})
    
    subject = "Request for Social Media Account Details and Login Metadata – Section 91 CrPC & 69(A) IT Act"
    
    body = f"""\
Respected Sir/Madam,
This is an official request under Section 91 of the Criminal Procedure Code, 1973, pertaining to an ongoing investigation into an online scam involving fraudulent activity on Meta platforms.

To aid the investigation, I request you to kindly provide the following information for the mobile numbers listed below:

1. Mobile Numbers Under Investigation:
{mobile_list}

2. Instagram and Facebook Account Linkages:
Please share all Instagram handles and Facebook profiles/pages linked to the above mobile numbers.

3. Account Access and Login Metadata:
For each account linked to the above numbers, kindly provide:
●	Platform (Instagram / Facebook)
●	Handle / Profile URL
●	Date of access or login
●	IP Address
●	Device Type (OS & Browser/App)
●	Login Location (City, State)
●   Linked profiles, if any, should also be included.

Please treat this request as urgent and confidential. The data may be shared securely with the undersigned via official communication channels.

Warm regards,
{investigation_metadata.get('investigation_officer', 'Inspector of Police')}
{investigation_metadata.get('station_name', 'Cyber Crime Unit')}
Email: {investigation_metadata.get('contact_email', 'nodel.aihackathon@gmail.com')}
Phone: {investigation_metadata.get('contact_phone', '9999999999')}
"""
    return subject, body