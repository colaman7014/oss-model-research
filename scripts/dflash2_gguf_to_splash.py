"""dflash2_gguf_to_splash.py IN.gguf OUTDIR: a Gemma 4 26B-A4B DFlash2 GGUF as the BF16 safetensors draft Splash loads.

F16 and F32 tensors are rounded to BF16, Q4_0 ones dequantized. The GGUF states no softcap order;
Splash accepts only `after_correction`, so the config says that.
Run: PYTHONPATH=<llama.cpp>/gguf-py uv run --no-project --with numpy --with pyyaml --with requests --with tqdm python ..."""
import json, struct, sys
from pathlib import Path
import numpy as np
from gguf import GGUFReader
from gguf.quants import dequantize

LAYER = {'attn_norm.weight': 'input_layernorm.weight', 'ffn_norm.weight': 'post_attention_layernorm.weight',
         'attn_q.weight': 'self_attn.q_proj.weight', 'attn_k.weight': 'self_attn.k_proj.weight', 'attn_v.weight': 'self_attn.v_proj.weight',
         'attn_output.weight': 'self_attn.o_proj.weight', 'attn_q_norm.weight': 'self_attn.q_norm.weight', 'attn_k_norm.weight': 'self_attn.k_norm.weight',
         'attn_conv_base': 'attention_conv.base_kernel', 'attn_conv_proj.weight': 'attention_conv.kernel_projection.weight',
         'ffn_conv_base': 'mlp_conv.base_kernel', 'ffn_conv_proj.weight': 'mlp_conv.kernel_projection.weight',
         'ffn_gate.weight': 'mlp.gate_proj.weight', 'ffn_up.weight': 'mlp.up_proj.weight', 'ffn_down.weight': 'mlp.down_proj.weight'}
MODEL = {'fc.weight': 'fc.weight', 'enc.output_norm.weight': 'hidden_norm.weight', 'output_norm.weight': 'norm.weight',
         'selector_hidden.weight': 'candidate_selector.hidden_projection.weight',
         'selector_predecessor.weight': 'candidate_selector.predecessor_codebook', 'selector_successor.weight': 'candidate_selector.successor_codebook'}


def bf16(x):
    """Nearest BF16, ties to even."""
    bits = np.ascontiguousarray(x, np.float32).view(np.uint32)
    return ((bits + 0x7FFF + ((bits >> 16) & 1)) >> 16).astype('<u2')


def main(source, out):
    reader = GGUFReader(source)
    get = lambda k: reader.fields[k].contents()
    tensors = {}
    for t in reader.tensors:
        if t.name.startswith('blk.'):
            _, layer, rest = t.name.split('.', 2)
            name = f'layers.{layer}.{LAYER[rest]}'
        else:
            name = MODEL[t.name]
        values = dequantize(t.data, t.tensor_type)
        assert values.shape == tuple(int(d) for d in reversed(t.shape)) and np.isfinite(values).all(), t.name
        tensors[name] = bf16(values), values.shape
    layers = get('dflash.block_count')
    assert len(tensors) == layers * len(LAYER) + len(MODEL)
    config = {
        'architectures': ['DFlash2DraftModel'], 'model_type': 'qwen3', 'dtype': 'bfloat16',
        'hidden_size': get('dflash.embedding_length'), 'intermediate_size': get('dflash.feed_forward_length'), 'num_hidden_layers': layers,
        'num_attention_heads': get('dflash.attention.head_count'), 'num_key_value_heads': get('dflash.attention.head_count_kv'),
        'head_dim': get('dflash.attention.key_length'), 'rms_norm_eps': 1e-6, 'hidden_act': 'silu', 'vocab_size': 262144,
        'rope_parameters': {'rope_theta': get('dflash.rope.freq_base'), 'rope_type': 'default'},
        'attention_bias': False, 'tie_word_embeddings': False, 'is_causal': False, 'num_target_layers': 30,
        'sliding_window': get('dflash.attention.sliding_window'), 'use_sliding_window': True, 'max_window_layers': layers,
        'layer_types': ['sliding_attention' if s else 'full_attention' for s in get('dflash.attention.sliding_window_pattern')],
        'dflash_config': {
            'block_size': get('dflash.block_size'), 'mask_token_id': get('tokenizer.ggml.mask_token_id'),
            # GGUF ids count the embedding as 0; Splash's name the layer whose output is read.
            'target_layer_ids': [i - 1 for i in get('dflash.target_layers')],
            'conv_kernel_size': get('dflash.conv_kernel_size'), 'conv_group_size': get('dflash.conv_group_size'),
            'selector_rank': get('dflash.selector_rank'), 'selector_top_k': get('dflash.selector_top_k'),
            'final_logit_softcapping': get('dflash.final_logit_softcapping'), 'selector_softcap_mode': 'after_correction'}}
    out = Path(out)
    out.mkdir(parents=True)
    (out / 'config.json').write_text(json.dumps(config, indent=1))
    header, offset = {'__metadata__': {'format': 'pt'}}, 0
    for name, (data, shape) in tensors.items():
        header[name] = {'dtype': 'BF16', 'shape': list(shape), 'data_offsets': [offset, offset + data.nbytes]}
        offset += data.nbytes
    blob = json.dumps(header).encode()
    blob += b' ' * (-len(blob) % 8)
    with (out / 'model.safetensors').open('wb') as f:
        f.write(struct.pack('<Q', len(blob)) + blob)
        for data, _ in tensors.values():
            f.write(data.tobytes())
    print(json.dumps(config['dflash_config']), config['layer_types'], len(tensors), offset)


main(*sys.argv[1:])
