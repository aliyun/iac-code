# 上传并纳管已有证书（ALIYUN::CAS::Certificate）

返回 [SSL 证书（CAS）产品入口](knowledge://clouds/aliyun/products/cas/cas.md)。

`ALIYUN::CAS::Certificate` 把已签发证书的内容与私钥上传到 SSL 证书服务统一管理，不向 CA 申请新证书；申请新证书改用 `ALIYUN::CAS::Order`，见[申请购买新证书](knowledge://clouds/aliyun/products/cas/certificate-order.md)。官方定义：[ALIYUN::CAS::Certificate](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-certificate#concept-xsc-jmm-4fb)。

## 输入约束与敏感数据

- `Cert`（证书内容）与 `Key`（证书私钥内容）必填，须使用 PEM 编码格式；排查上传失败时先核对内容是否为合法 PEM。
- `Name` 必填，为自定义证书名称，同一用户下不可重复。名称冲突是常见失败点：账号下已存在同名证书时，再次上传会因唯一性约束冲突；排查创建失败先确认名称是否已被占用，纳管多张证书时提前规划命名。复用已有证书时，优先让下游资源直接引用既有证书的 `CertId`，而不是在栈内重复上传；确需纳管新内容时再创建本资源，并保证名称不与已有证书重复。
- 三个必填输入均为调用方提供的字符串（通常经 `Ref` 引用参数），不来自其他资源的返回值。
- `Key` 为敏感数据：由调用方经参数注入，私钥参数设置 `NoEcho: true` 避免控制台与日志回显，不在模板中硬编码明文私钥或真实证书内容。最短私钥参数片段：

```json
"<私钥参数名>": { "Type": "String", "NoEcho": true }
```

- 官方定义未对 `Cert`/`Key` 给出枚举或范围约束，证书内容为任意长文本；不要为参数设置与内容不符的 `AllowedValues` 或长度限制，以免拒绝或截断合法证书链。
- `Lang`（请求与接收消息的语言类型）与 `SourceIp`（请求的源 IP 地址）是描述请求本身的可选元信息，不描述证书内容；纯上传纳管无相应需求时可不提供，不主动补齐默认值。官方文档未列出 `Lang` 的可用取值，需要时查询官方 schema，不得凭字段名猜测。

## 输出与条件化引用

- 官方资源页列出的输出属性只有 `CertId`（证书 ID），用 `Fn::GetAtt` 获取，不得写入其他未在官方文档出现的属性名。最短输出片段：

```json
"<证书ID输出名>": { "Label": "<输出标签>", "Value": { "Fn::GetAtt": ["<证书逻辑ID>", "CertId"] } }
```

- `Ref` 引用已声明的 `Certificate` 资源在结构上合法，返回该资源的主标识。
- 资源按环境条件化创建时，`CertId` 输出的条件挂载规则见[按环境启用证书资源](knowledge://clouds/aliyun/products/cas/certificate-conditions.md)。

## 易错边界

- 上传纳管不会自动把证书部署到负载均衡、CDN 等下游服务；下游绑定属其他产品资源，须按其各自定义声明。
- 模板静态校验不验证 PEM 内容是否真实有效、名称是否已被占用；这类错误只在服务端实际创建时暴露。
