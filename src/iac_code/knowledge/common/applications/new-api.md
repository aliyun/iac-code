# New API 钱包充值与易支付对接

New-API 与 BEpusdt 同机共存时，易支付下单到 BEpusdt 的 `/submit.php`，支付成功后 BEpusdt v1.24.4 用 GET 向 New API 的 `/api/user/epay/notify` 发送服务端通知。两条链路方向相反，和是否共用一台服务器无关。

- 下单时，New API 生成订单和签名参数，客户端向易支付网关提交。支付接口地址填网关基址。
- 钱包充值的回调基址填网关可达的 **New API 商户基址**。New API 会追加 `/api/user/epay/notify` 生成 `notify_url`。不要重复填写路径。商户端虽兼容 GET 和 POST，代理必须允许网关发来的 GET，保留查询参数，让 New API 验签并处理充值。
- `return_url` 仅供用户浏览器跳转，不能代替服务端通知或作为到账依据。订阅支付另有路由。

使用反向代理时，可按域名分别转发给商户与网关，也可按路径分流。检查转发后的服务和路径，特别是支付前缀的匹配范围与重写规则。画图时分开标明下单和充值通知的最终接收方。

参考 [New API 生成订单](https://github.com/QuantumNous/new-api/blob/0143253591179419b6a1a374ee8e350018dd6c66/controller/topup.go#L339-L355)、[商户通知处理](https://github.com/QuantumNous/new-api/blob/0143253591179419b6a1a374ee8e350018dd6c66/router/api-router.go#L89-L90)、[BEpusdt 下单](https://github.com/v03413/BEpusdt/blob/v1.24.4/app/router/epay.go)及[异步通知](https://github.com/v03413/BEpusdt/blob/v1.24.4/app/task/notify/notify.go#L61-L64)。
