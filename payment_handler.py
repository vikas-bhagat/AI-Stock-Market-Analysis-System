"""
Unified Payment Gateway Handler
Supports: Razorpay, Stripe, PayU
"""
import os
from datetime import datetime

# Payment Gateway Configuration
RAZORPAY_ENABLED = True
STRIPE_ENABLED = True
PAYU_ENABLED = True

# Gateway credentials (should be moved to environment variables in production)
RAZORPAY_KEY_ID = os.getenv('RAZORPAY_KEY_ID', 'rzp_test_dummy')
RAZORPAY_KEY_SECRET = os.getenv('RAZORPAY_KEY_SECRET', 'dummy_secret')

STRIPE_PUBLIC_KEY = os.getenv('STRIPE_PUBLIC_KEY', 'pk_test_dummy')
STRIPE_SECRET_KEY = os.getenv('STRIPE_SECRET_KEY', 'sk_test_dummy')

PAYU_MERCHANT_KEY = os.getenv('PAYU_MERCHANT_KEY', 'dummy_key')
PAYU_MERCHANT_SALT = os.getenv('PAYU_MERCHANT_SALT', 'dummy_salt')

class PaymentHandler:
    """Abstraction layer for multiple payment gateways"""
    
    def __init__(self, gateway='razorpay'):
        """
        Initialize payment handler
        gateway: 'razorpay', 'stripe', or 'payu'
        """
        self.gateway = gateway.lower()
        self.client = None
        
        if self.gateway == 'razorpay' and RAZORPAY_ENABLED:
            try:
                import razorpay
                self.client = razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))
            except ImportError:
                print("Razorpay SDK not installed. Run: pip install razorpay")
                
        elif self.gateway == 'stripe' and STRIPE_ENABLED:
            try:
                import stripe
                stripe.api_key = STRIPE_SECRET_KEY
                self.client = stripe
            except ImportError:
                print("Stripe SDK not installed. Run: pip install stripe")
                
        elif self.gateway == 'payu' and PAYU_ENABLED:
            # PayU doesn't have an official Python SDK, we'll use REST API
            self.client = 'payu_rest'
    
    def create_order(self, amount, currency='INR', receipt=None):
        """
        Create payment order
        amount: in smallest currency unit (paise for INR, cents for USD)
        currency: INR, USD, etc.
        receipt: order reference ID
        """
        if self.gateway == 'razorpay':
            return self._razorpay_create_order(amount, currency, receipt)
        elif self.gateway == 'stripe':
            return self._stripe_create_order(amount, currency, receipt)
        elif self.gateway == 'payu':
            return self._payu_create_order(amount, currency, receipt)
    
    def _razorpay_create_order(self, amount, currency, receipt):
        """Create Razorpay order"""
        if not self.client:
            return {'error': 'Razorpay client not initialized'}
        
        try:
            order = self.client.order.create({
                'amount': amount,
                'currency': currency,
                'receipt': receipt or f'order_{datetime.now().timestamp()}',
                'payment_capture': 1
            })
            return {
                'success': True,
                'order_id': order['id'],
                'amount': order['amount'],
                'currency': order['currency'],
                'gateway': 'razorpay'
            }
        except Exception as e:
            return {'error': str(e)}
    
    def _stripe_create_order(self, amount, currency, receipt):
        """Create Stripe PaymentIntent"""
        if not self.client:
            return {'error': 'Stripe client not initialized'}
        
        try:
            intent = self.client.PaymentIntent.create(
                amount=amount,
                currency=currency.lower(),
                metadata={'order_id': receipt or f'order_{datetime.now().timestamp()}'}
            )
            return {
                'success': True,
                'order_id': intent['id'],
                'client_secret': intent['client_secret'],
                'amount': intent['amount'],
                'currency': intent['currency'].upper(),
                'gateway': 'stripe'
            }
        except Exception as e:
            return {'error': str(e)}
    
    def _payu_create_order(self, amount, currency, receipt):
        """Create PayU transaction (simplified placeholder)"""
        # PayU requires hash generation and form submission
        # This is a simplified placeholder for demonstration
        import hashlib
        
        txnid = receipt or f'TXN{datetime.now().timestamp()}'
        
        # Generate PayU hash (simplified - actual implementation needs all params)
        hash_string = f"{PAYU_MERCHANT_KEY}|{txnid}|{amount}|ProductInfo|FirstName|Email|||||||||||{PAYU_MERCHANT_SALT}"
        hash_value = hashlib.sha512(hash_string.encode()).hexdigest()
        
        return {
            'success': True,
            'order_id': txnid,
            'amount': amount,
            'currency': currency,
            'hash': hash_value,
            'gateway': 'payu',
            'merchant_key': PAYU_MERCHANT_KEY
        }
    
    def verify_payment(self, payment_id, order_id=None, signature=None):
        """
        Verify payment after completion
        Returns: {'verified': True/False, 'payment_id': str, 'status': str}
        """
        if self.gateway == 'razorpay':
            return self._razorpay_verify(payment_id, order_id, signature)
        elif self.gateway == 'stripe':
            return self._stripe_verify(payment_id)
        elif self.gateway == 'payu':
            return self._payu_verify(payment_id)
    
    def _razorpay_verify(self, payment_id, order_id, signature):
        """Verify Razorpay payment signature"""
        if not self.client:
            return {'verified': False, 'error': 'Client not initialized'}
        
        try:
            # Verify signature
            params_dict = {
                'razorpay_order_id': order_id,
                'razorpay_payment_id': payment_id,
                'razorpay_signature': signature
            }
            self.client.utility.verify_payment_signature(params_dict)
            
            # Fetch payment details
            payment = self.client.payment.fetch(payment_id)
            
            return {
                'verified': True,
                'payment_id': payment_id,
                'status': payment['status'],
                'amount': payment['amount'],
                'gateway': 'razorpay'
            }
        except Exception as e:
            return {'verified': False, 'error': str(e)}
    
    def _stripe_verify(self, payment_id):
        """Verify Stripe payment"""
        if not self.client:
            return {'verified': False, 'error': 'Client not initialized'}
        
        try:
            intent = self.client.PaymentIntent.retrieve(payment_id)
            return {
                'verified': intent['status'] == 'succeeded',
                'payment_id': payment_id,
                'status': intent['status'],
                'amount': intent['amount'],
                'gateway': 'stripe'
            }
        except Exception as e:
            return {'verified': False, 'error': str(e)}
    
    def _payu_verify(self, payment_id):
        """Verify PayU payment (placeholder for webhook verification)"""
        # PayU verification happens via webhook callback
        # This is a simplified placeholder
        return {
            'verified': True,  # Would check webhook signature in production
            'payment_id': payment_id,
            'status': 'success',
            'gateway': 'payu'
        }

# Gateway availability checker
def get_available_gateways():
    """Returns list of available payment gateways"""
    gateways = []
    
    if RAZORPAY_ENABLED:
        gateways.append({
            'id': 'razorpay',
            'name': 'Razorpay',
            'supports': ['INR', 'USD'],
            'methods': ['UPI', 'Card', 'Net Banking', 'Wallet']
        })
    
    if STRIPE_ENABLED:
        gateways.append({
            'id': 'stripe',
            'name': 'Stripe',
            'supports': ['USD', 'EUR', 'GBP', 'INR'],
            'methods': ['Card', 'Apple Pay', 'Google Pay']
        })
    
    if PAYU_ENABLED:
        gateways.append({
            'id': 'payu',
            'name': 'PayU',
            'supports': ['INR'],
            'methods': ['UPI', 'Card', 'Net Banking', 'EMI']
        })
    
    return gateways
