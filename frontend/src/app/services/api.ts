import { Injectable } from '@angular/core';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Observable, catchError, throwError } from 'rxjs';

export interface ApiError {
  code: string;
  message: string;
  details?: any;
}

@Injectable({ providedIn: 'root' })
export class ApiService {
  private base = '/api/v1';

  constructor(private http: HttpClient) {}

  get<T>(path: string): Observable<T> {
    return this.http.get<T>(`${this.base}${path}`).pipe(catchError(this.handle));
  }

  post<T>(path: string, body: any): Observable<T> {
    return this.http.post<T>(`${this.base}${path}`, body).pipe(catchError(this.handle));
  }

  patch<T>(path: string, body: any): Observable<T> {
    return this.http.patch<T>(`${this.base}${path}`, body).pipe(catchError(this.handle));
  }

  delete(path: string): Observable<any> {
    return this.http.delete(`${this.base}${path}`).pipe(catchError(this.handle));
  }

  private handle(err: HttpErrorResponse) {
    const body = err.error;
    let message = err.message || 'Request failed';
    let code = 'error';
    if (body) {
      if (typeof body === 'string') message = body;
      else if (body.detail) {
        message = typeof body.detail === 'string' ? body.detail : (body.detail.message || message);
        code = body.code || code;
      } else if (body.message) {
        message = body.message;
        code = body.code || code;
      }
    }
    return throwError(() => ({ code, message, status: err.status } as ApiError));
  }
}
