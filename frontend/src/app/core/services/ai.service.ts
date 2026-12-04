import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Observable, catchError, throwError } from 'rxjs';
import { environment } from '../../../environments/environment';
import {
  AnomalyResponse,
  AskResponse,
  CancellationRiskResponse,
  ForecastResponse,
  PricingResponse,
  RateModelResponse,
  RateQuoteRequest,
  RateQuoteResponse,
  SegmentResponse
} from '../models/ai.model';

@Injectable({ providedIn: 'root' })
export class AiService {
  private http = inject(HttpClient);
  private baseUrl = environment.aiUrl;

  getForecast(days = 30): Observable<ForecastResponse> {
    return this.http.get<ForecastResponse>(`${this.baseUrl}/forecast`, { params: { days } }).pipe(catchError(this.handleError));
  }

  getAnomalies(limit = 10): Observable<AnomalyResponse> {
    return this.http.get<AnomalyResponse>(`${this.baseUrl}/anomalies`, { params: { limit } }).pipe(catchError(this.handleError));
  }

  getCancellationRisk(limit = 10): Observable<CancellationRiskResponse> {
    return this.http
      .get<CancellationRiskResponse>(`${this.baseUrl}/cancellation-risk`, { params: { limit } })
      .pipe(catchError(this.handleError));
  }

  getPricing(): Observable<PricingResponse> {
    return this.http.get<PricingResponse>(`${this.baseUrl}/pricing`).pipe(catchError(this.handleError));
  }

  getSegments(): Observable<SegmentResponse> {
    return this.http.get<SegmentResponse>(`${this.baseUrl}/segments`).pipe(catchError(this.handleError));
  }

  getRateModel(): Observable<RateModelResponse> {
    return this.http.get<RateModelResponse>(`${this.baseUrl}/rate-model`).pipe(catchError(this.handleError));
  }

  quoteRate(request: RateQuoteRequest): Observable<RateQuoteResponse> {
    return this.http
      .post<RateQuoteResponse>(`${this.baseUrl}/rate-quote`, request)
      .pipe(catchError(this.handleError));
  }

  ask(question: string): Observable<AskResponse> {
    return this.http.post<AskResponse>(`${this.baseUrl}/ask`, { question }).pipe(catchError(this.handleError));
  }

  private handleError(error: HttpErrorResponse) {
    const detail = error.error?.detail;
    let message = `AI service error (${error.status})`;
    if (error.status === 0) {
      message = 'The AI service is not reachable. Start it with: cd ai-service && uvicorn app.main:app --port 8000';
    } else if (typeof detail === 'string') {
      message = detail;
    } else if (Array.isArray(detail)) {
      // FastAPI request validation errors: [{ loc: ['body', 'nights'], msg: '...' }, ...]
      message =
        detail
          .map((d: { loc?: unknown[]; msg?: string }) => [d.loc?.[d.loc.length - 1], d.msg].filter(Boolean).join(': '))
          .join('; ') || message;
    }
    return throwError(() => new Error(message));
  }
}
