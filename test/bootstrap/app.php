<?php

use Illuminate\Foundation\Application;
use Illuminate\Foundation\Configuration\Exceptions;
use Illuminate\Foundation\Configuration\Middleware;

return Application::configure(basePath: dirname(__DIR__))
    ->withRouting(
        web: __DIR__.'/../routes/web.php',
        api: [
            __DIR__.'/../routes/api.php',

            __DIR__.'/../App/Modules/User/routes/api.php',
            __DIR__.'/../App/Modules/Conversation/routes/api.php', 
            __DIR__.'/../App/Modules/Message/routes/api.php',
            __DIR__.'/../App/Modules/Invoice/routes/api.php',
        ],
        commands: __DIR__.'/../routes/console.php',
        health: '/up',
    )
    ->withMiddleware(function (Middleware $middleware) {
        // SPA uses Bearer tokens (Sanctum personal access tokens), not session cookies.
        // statefulApi() was forcing every API request through StartSession + CSRF middleware
        // for no benefit — removed for ~50-200ms speedup per request.

        $middleware->validateCsrfTokens(except: [
            'api/invoices/upload',
        ]);
    })

    ->withExceptions(function (Exceptions $exceptions): void {
        //
    })->create();
