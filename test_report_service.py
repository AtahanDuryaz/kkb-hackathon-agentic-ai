"""
FastAPI Report Service Test Script
report_service.py'yi test etmek için örnek istekler
"""

import requests
import json
from datetime import date, timedelta

# Servis URL'i
BASE_URL = "http://localhost:8000"

def test_health_check():
    """Health check endpoint'ini test et"""
    print("\n" + "="*60)
    print("🔍 Test 1: Health Check")
    print("="*60)
    
    response = requests.get(f"{BASE_URL}/health")
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    print("✅ Health check passed!")


def test_generate_report():
    """Generate report endpoint'ini test et"""
    print("\n" + "="*60)
    print("🔍 Test 2: Generate Report")
    print("="*60)
    
    # Test payload
    payload = {
        "corporate_data": {
            "company_name": "ABC İnşaat Ltd. Şti.",
            "trade_registry_no": "123456",
            "start_date": "2024-01-01",
            "end_date": "2024-12-31"
        },
        "evidence_config": {
            "news_sources": ["resmi_gazete"],
            "sentiment_analysis": True,
            "include_partners": True
        }
    }
    
    print("\n📤 Request Payload:")
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    
    response = requests.post(
        f"{BASE_URL}/generate_report",
        json=payload,
        timeout=30
    )
    
    print(f"\n📥 Response Status: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"\n✅ Success: {result['success']}")
        print(f"📊 Message: {result['message']}")
        print(f"📈 Total Bans: {result['total_bans']}")
        print(f"⚠️  Active Bans: {result['active_bans']}")
        
        # Final report kontrolü
        if result.get('final_report'):
            final_report = result['final_report']
            print("\n" + "-"*60)
            print("📋 Final Report Sections:")
            print("-"*60)
            
            # Corporate
            print("\n1️⃣ CORPORATE:")
            corporate = final_report.get('corporate', {})
            print(f"   Company: {corporate.get('company_name')}")
            print(f"   Registry No: {corporate.get('trade_registry_no')}")
            
            # Evidence
            print("\n2️⃣ EVIDENCE:")
            evidence = final_report.get('evidence', {})
            search_results = evidence.get('agent_search_results', [])
            print(f"   Search Results: {len(search_results)} records")
            if search_results:
                print(f"   First Result: {search_results[0].get('title')}")
            
            # Sentiment
            print("\n3️⃣ SENTIMENT:")
            sentiment = final_report.get('sentiment', {})
            print(f"   Overall Score: {sentiment.get('overall_sentiment_score')}")
            breakdown = sentiment.get('sentiment_breakdown', {})
            print(f"   Breakdown: Positive={breakdown.get('positive')}, "
                  f"Neutral={breakdown.get('neutral')}, "
                  f"Negative={breakdown.get('negative')}")
            
            # Dashboard
            print("\n4️⃣ DASHBOARD:")
            dashboard = final_report.get('dashboard', {})
            print(f"   Risk Level: {dashboard.get('risk_level')}")
            print(f"   Is Banned: {dashboard.get('is_banned')}")
            print(f"   Confidence Score: {dashboard.get('confidence_score')}")
            print(f"   Timeline Events: {len(dashboard.get('timeline', []))}")
            
            # Summary
            if dashboard.get('summary_text'):
                print("\n📝 Executive Summary (first 300 chars):")
                print(dashboard['summary_text'][:300] + "...")
        
        print("\n" + "="*60)
        print("✅ Generate Report Test PASSED!")
        print("="*60)
        
    else:
        print(f"\n❌ Error: {response.text}")
        raise Exception("Generate report failed")


def test_check_ban():
    """Check ban endpoint'ini test et"""
    print("\n" + "="*60)
    print("🔍 Test 3: Check Ban (Quick Search)")
    print("="*60)
    
    response = requests.post(
        f"{BASE_URL}/check_ban",
        params={
            "company_name": "ABC İnşaat",
            "only_active": True
        },
        timeout=15
    )
    
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"\n✅ Banned: {result['banned']}")
        print(f"📊 Total Bans: {result['total_bans']}")
        print(f"⚠️  Active Bans: {result['active_bans']}")
        print("✅ Check Ban Test PASSED!")
    else:
        print(f"❌ Error: {response.text}")


def test_invalid_request():
    """Geçersiz istek testi"""
    print("\n" + "="*60)
    print("🔍 Test 4: Invalid Request (Error Handling)")
    print("="*60)
    
    # Eksik alan ile istek
    payload = {
        "corporate_data": {
            "company_name": "Test"
            # trade_registry_no eksik
        }
    }
    
    response = requests.post(
        f"{BASE_URL}/generate_report",
        json=payload,
        timeout=15
    )
    
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 422:  # Validation error
        print("✅ Validation error correctly returned!")
    else:
        print(f"Response: {response.text}")


def save_sample_report():
    """Örnek rapor JSON'unu dosyaya kaydet"""
    print("\n" + "="*60)
    print("💾 Saving Sample Report to File")
    print("="*60)
    
    payload = {
        "corporate_data": {
            "company_name": "Örnek İnşaat A.Ş.",
            "trade_registry_no": "987654",
            "start_date": (date.today() - timedelta(days=365)).isoformat(),
            "end_date": date.today().isoformat()
        }
    }
    
    response = requests.post(
        f"{BASE_URL}/generate_report",
        json=payload
    )
    
    if response.status_code == 200:
        result = response.json()
        
        # Sadece final_report kısmını kaydet
        if result.get('final_report'):
            with open('sample_report.json', 'w', encoding='utf-8') as f:
                json.dump(result['final_report'], f, indent=2, ensure_ascii=False)
            
            print("✅ Sample report saved to: sample_report.json")
            print(f"   Report size: {len(json.dumps(result['final_report']))} bytes")
        
        # Tüm response'u da kaydet
        with open('full_response.json', 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        
        print("✅ Full response saved to: full_response.json")


if __name__ == "__main__":
    print("\n" + "="*60)
    print("🚀 FASTAPI REPORT SERVICE TEST SUITE")
    print("="*60)
    print(f"📍 Base URL: {BASE_URL}")
    print("\nℹ️  Make sure the service is running:")
    print("   python report_service.py")
    print("="*60)
    
    try:
        # Test 1: Health Check
        test_health_check()
        
        # Test 2: Generate Report (Ana test)
        test_generate_report()
        
        # Test 3: Quick Ban Check
        test_check_ban()
        
        # Test 4: Error Handling
        test_invalid_request()
        
        # Bonus: Sample Report Kaydetme
        save_sample_report()
        
        print("\n" + "="*60)
        print("🎉 ALL TESTS PASSED!")
        print("="*60)
        
    except Exception as e:
        print("\n" + "="*60)
        print(f"❌ TEST FAILED: {e}")
        print("="*60)
        raise
