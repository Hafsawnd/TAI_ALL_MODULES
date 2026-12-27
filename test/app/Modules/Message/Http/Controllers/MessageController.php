<?php

namespace App\Modules\Message\Http\Controllers;

use App\Modules\Message\Models\Message;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Http;
use App\Modules\Conversation\Models\Conversation;

class MessageController
{
public function getMessages($id)
{
    $messages = Message::where('id_conv', $id)
        ->orderBy('sent_at')
        ->orderBy('id_msg')
        ->get()
        ->map(function ($m) {
            return [
                'id_msg'     => $m->id_msg,
                'id_conv'    => $m->id_conv,
                'sender'     => $m->sender,
                'content'    => $m->content,
                'response'   => $m->response,
                'tables'     => $m->tables,
                'error'      => $m->error,
                'sent_at'    => $m->sent_at,
                'created_at' => $m->created_at,
            ];
        });

    return response()->json($messages);
}
        /**
     * Display the module welcome screen
     *
     * @return \Illuminate\Http\Response
     */

    public function create(Request $request): JsonResponse
    {
        set_time_limit(300);

        $data = $request->validate([
            'id_conv' => 'required|integer|exists:conversations,id_conv',
            'sender'  => 'required|string',
            'content' => 'required|string',
            'sent_at' => 'nullable|date',
        ]);

        $sentAt = !empty($data['sent_at']) ? \Carbon\Carbon::parse($data['sent_at']) : now();

        $apiResponse = Http::timeout(1000)->post('http://localhost:8010/ask', [
            'question' => $data['content'],
        ]);

        if (!$apiResponse->successful()) {
            return response()->json([
                'status' => 502,
                'returned' => 'AI service unavailable',
            ], 502);
        }

        $payload = $apiResponse->json();

        $tablesOut = [];
        $errors = [];
        foreach (($payload['tables'] ?? []) as $title => $table) {
            $tablesOut[] = [
                'title' => $title,
                'rows'  => $table['rows'] ?? [],
            ];
            if (!empty($table['error'])) {
                $errors[] = $title . ': ' . $table['error'];
            }
        }

        $message = Message::create([
            'id_conv'  => $data['id_conv'],
            'sender'   => $data['sender'],
            'content'  => $data['content'],
            'response' => $payload['summary'] ?? $payload['reply'] ?? null,
            'tables'   => !empty($tablesOut) ? $tablesOut : null,
            'error'    => !empty($errors) ? implode("\n", $errors) : null,
            'sent_at'  => $sentAt,
        ]);

        return response()->json([
            'status' => 200,
            'returned' => 'message created successfully',
            'message' => $message,
        ], 200);
    }
}
