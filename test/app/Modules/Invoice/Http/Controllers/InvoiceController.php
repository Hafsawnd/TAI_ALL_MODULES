<?php

namespace App\Modules\Invoice\Http\Controllers;

use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use App\Modules\Invoice\Models\Invoice;
use App\Modules\User\Models\User;
use Illuminate\Support\Facades\Process;
use Symfony\Component\Process\Exception\ProcessFailedException;


class InvoiceController
{

    /**
     * Display the module welcome screen
     *
     * @return \Illuminate\Http\Response
     */


    public function index($id_user): JsonResponse
    {
        $invoices = Invoice::where('id_user', $id_user)
            ->orderBy('created_at', 'desc')
            ->get();

        return response()->json($invoices);
    }


    public function update(Request $request, $id): JsonResponse
    {
        $invoice = Invoice::query()
            ->where('id_user', auth()->id())
            ->where('id_invoice', $id)
            ->firstOrFail();

        if (!$invoice) {
            return response()->json(['message' => 'Invoice not found'], 404);
        }

        $validated = $request->validate([
            'supplier_name' => 'nullable|string|max:255',
            'numero_invoice' => 'nullable|string|max:100',
            'ICE' => 'nullable|string|max:50',
            'amount' => 'required|numeric',
            'designation' => 'nullable|string',
            'currency' => 'required|string|max:10',
            'status' => 'required|in:pending,validated',
            'date_invoice' => 'nullable|date',
        ]);
        $invoice->update($validated);

        return response()->json($invoice);
    }

    public function destroy($id): JsonResponse
    {
        $invoice = Invoice::query()
            ->where('id_invoice', $id)
            ->firstOrFail();

        if (!$invoice) {
            return response()->json(['message' => 'Invoice not found'], 404);
        }

        $invoice->delete();

        return response()->json(['message' => 'Invoice deleted successfully']);
    }

    public function upload(Request $request): JsonResponse
    {
        try {
            $request->validate(['invoice' => 'required|mimes:pdf|max:1240']);

            $file = $request->file('invoice');
            $fileName = $file->getClientOriginalName();

            $path = $file->store('invoices', 'public');
            $absolutePath = storage_path('app/public/' . $path);

            $result = Process::env([
                'PYTHONHASHSEED' => '0',
            ])->run([
                        'python',
                        base_path('storage/scripts/JsonInvoice.py'),
                        auth()->id(),
                        $absolutePath,
                        $fileName
                    ]);

            if (!$result->successful()) {
                return response()->json([
                    'exit_code' => $result->exitCode(),
                    'error_output' => $result->errorOutput(),
                    'standard_output' => $result->output(),
                ], 500);
            }

            $pythonData = json_decode($result->output(), true);

            $invoice = Invoice::create([
                'id_user' => auth()->id(),
                'path' => $path,
                'file_name' => $fileName,
                'supplier_name' => $pythonData['supplier_name'],
                'numero_invoice' => $pythonData['numero_invoice'],
                'ICE' => $pythonData['ICE'],
                'amount' => $pythonData['amount'],
                'designation' => $pythonData['designation'],
                'currency' => $pythonData['currency'],
                'status' => $pythonData['status'],
                'date_invoice' => $pythonData['date_invoice'] ?: now()->format('Y-m-d'),
            ]);

            return response()->json($invoice, 201);

        } catch (\Exception $e) {
            return response()->json([
                'error' => $e->getMessage(),
            ], 500);
        }
    }
}
