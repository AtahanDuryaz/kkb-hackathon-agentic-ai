"""
CLI (Command Line Interface) modülü
Typer kütüphanesi ile komut satırı arayüzü
"""

import typer
from typing import Optional
from datetime import datetime, date as date_type
import sys

from .db import get_db, upsert_yasak_kaydi, deactivate_expired_bans
from .parser import download_pdf_to_memory, pdf_bytes_to_records
from .utils import get_date_range
from .config import settings

app = typer.Typer(
    name="rg-scraper",
    help="Resmi Gazete Yasaklama Kararları Scraper"
)


@app.command()
def backfill(
    start_date: str = typer.Argument(
        ..., 
        help="Başlangıç tarihi (YYYY-MM-DD formatında, örn: 2024-01-01)"
    ),
    end_date: str = typer.Argument(
        ..., 
        help="Bitiş tarihi (YYYY-MM-DD formatında, örn: 2024-12-31)"
    ),
    use_gpu: bool = typer.Option(
        True,
        "--gpu/--cpu",
        help="OCR için GPU kullan"
    )
):
    """
    Belirtilen tarih aralığındaki tüm RG PDF'lerini işle ve DB'ye kaydet
    
    Örnek:
        rg-scraper backfill 2024-01-01 2024-03-31
    """
    typer.echo(f"🚀 Backfill başlatılıyor...")
    typer.echo(f"   Tarih Aralığı: {start_date} → {end_date}")
    typer.echo(f"   GPU: {use_gpu}")
    
    try:
        # Tarih aralığını parse et
        start = datetime.strptime(start_date, "%Y-%m-%d").date()
        end = datetime.strptime(end_date, "%Y-%m-%d").date()
        
        # Tarih listesini al
        dates = get_date_range(start, end)
        total = len(dates)
        
        typer.echo(f"\n📅 İşlenecek tarih sayısı: {total}\n")
        
        success_count = 0
        error_count = 0
        
        with get_db() as db:
            for idx, process_date in enumerate(dates, 1):
                date_str = process_date.strftime("%Y-%m-%d")
                typer.echo(f"[{idx}/{total}] {date_str} işleniyor...")
                
                try:
                    # PDF'i indir
                    pdf_bytes, pdf_url = download_pdf_to_memory(process_date)
                    
                    if not pdf_bytes:
                        typer.echo(f"  ⚠️  PDF bulunamadı, atlanıyor.")
                        continue
                    
                    # PDF'i parse et
                    records = pdf_bytes_to_records(
                        pdf_bytes=pdf_bytes,
                        pdf_url=pdf_url,
                        use_gpu=use_gpu
                    )
                    
                    # Kayıtları upsert et
                    for record in records:
                        upsert_yasak_kaydi(db, record, commit=False)
                    
                    # Toplu commit
                    db.commit()
                    
                    success_count += 1
                    typer.echo(f"  ✅ {len(records)} kayıt işlendi")
                    
                except Exception as e:
                    error_count += 1
                    typer.echo(f"  ❌ Hata: {e}")
                    db.rollback()
                    continue
        
        typer.echo(f"\n{'='*60}")
        typer.echo(f"✅ Backfill tamamlandı!")
        typer.echo(f"   Başarılı: {success_count}")
        typer.echo(f"   Hatalı: {error_count}")
        typer.echo(f"{'='*60}\n")
        
    except Exception as e:
        typer.echo(f"❌ Kritik hata: {e}", err=True)
        raise typer.Exit(code=1)


@app.command()
def daily(
    use_gpu: bool = typer.Option(
        True,
        "--gpu/--cpu",
        help="OCR için GPU kullan"
    ),
    deactivate: bool = typer.Option(
        True,
        "--deactivate/--no-deactivate",
        help="Süresi dolmuş yasakları deaktive et"
    )
):
    """
    Bugünkü RG PDF'ini işle ve DB'ye kaydet
    
    Önce süresi dolmuş yasakları deaktive eder,
    ardından bugünün PDF'ini işler.
    
    Örnek:
        rg-scraper daily
        rg-scraper daily --cpu --no-deactivate
    """
    today = date_type.today()
    typer.echo(f"🚀 Günlük işlem başlatılıyor...")
    typer.echo(f"   Tarih: {today.strftime('%Y-%m-%d')}")
    typer.echo(f"   GPU: {use_gpu}")
    
    try:
        with get_db() as db:
            # Adım 1: Süresi dolmuş yasakları deaktive et
            if deactivate:
                typer.echo("\n📋 Süresi dolmuş yasaklar kontrol ediliyor...")
                deactivated_count = deactivate_expired_bans(db, today, commit=False)
                typer.echo(f"  ✅ {deactivated_count} yasak deaktive edildi")
            
            # Adım 2: Bugünün PDF'ini işle
            typer.echo(f"\n📄 {today.strftime('%Y-%m-%d')} PDF'i işleniyor...")
            
            try:
                # PDF'i indir
                pdf_bytes, pdf_url = download_pdf_to_memory(today)
                
                if not pdf_bytes:
                    typer.echo("  ⚠️  Bugün için PDF bulunamadı")
                    return
                
                # PDF'i parse et
                records = pdf_bytes_to_records(
                    pdf_bytes=pdf_bytes,
                    pdf_url=pdf_url,
                    use_gpu=use_gpu
                )
                
                # Kayıtları upsert et
                for record in records:
                    upsert_yasak_kaydi(db, record, commit=False)
                
                # Toplu commit
                db.commit()
                
                typer.echo(f"  ✅ {len(records)} kayıt işlendi")
                
            except Exception as e:
                typer.echo(f"  ❌ Hata: {e}")
                db.rollback()
                raise
        
        typer.echo(f"\n{'='*60}")
        typer.echo(f"✅ Günlük işlem tamamlandı!")
        typer.echo(f"{'='*60}\n")
        
    except Exception as e:
        typer.echo(f"❌ Kritik hata: {e}", err=True)
        raise typer.Exit(code=1)


@app.command()
def scrape(
    date: str = typer.Argument(
        ..., 
        help="Tarih (YYYYMMDD formatında, örn: 20251129)"
    ),
    output: Optional[str] = typer.Option(
        None,
        "--output", "-o",
        help="Çıktı JSON dosya yolu"
    ),
    save_db: bool = typer.Option(
        True,
        "--save-db/--no-db",
        help="Veritabanına kaydet"
    ),
    use_gpu: bool = typer.Option(
        True,
        "--gpu/--cpu",
        help="OCR için GPU kullan"
    )
):
    """
    Belirtilen tarih için Resmi Gazete'den yasaklama kararlarını çeker
    """
    typer.echo(f"🚀 Scraping başlatılıyor: {date}")
    typer.echo(f"   GPU: {use_gpu}")
    typer.echo(f"   Veritabanı: {save_db}")
    
    # TODO: Ana scraping fonksiyonunu çağır
    typer.echo("✅ İşlem tamamlandı!")


@app.command()
def search(
    company_name: Optional[str] = typer.Option(None, "--name", "-n", help="Şirket adı"),
    tax_id: Optional[str] = typer.Option(None, "--tax", "-t", help="Vergi No"),
    registry_no: Optional[str] = typer.Option(None, "--registry", "-r", help="Sicil No")
):
    """
    Veritabanında yasaklı şirket arama
    """
    typer.echo("🔍 Arama yapılıyor...")
    # TODO: Veritabanı arama fonksiyonunu çağır


@app.command()
def stats():
    """
    Veritabanı istatistiklerini göster
    """
    typer.echo("📊 İstatistikler:")
    # TODO: İstatistik fonksiyonunu çağır


if __name__ == "__main__":
    app()
