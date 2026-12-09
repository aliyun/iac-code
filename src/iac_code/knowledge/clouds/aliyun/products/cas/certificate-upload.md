# 上传并纳管已有证书（ALIYUN::CAS::Certificate）

产品入口：[SSL 证书（CAS）](knowledge://clouds/aliyun/products/cas/cas.md)。本专题覆盖把已持有的 PEM 证书内容与私钥上传到 SSL 证书服务统一纳管，适用于第三方签发、自购或续期替换的证书需要进入阿里云管理面的场景；本资源不发起新签发，需要新证书见[申请新证书（证书订单）](knowledge://clouds/aliyun/products/cas/certificate-order.md)。

## 资源输入与命名复用

以下约束依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-certificate#concept-xsc-jmm-4fb)。属性均位于资源 `Properties` 下，为平级字段，无嵌套配置对象或列表项，不得凭字段名或 API/SDK 参数推断 ROS 层级。

- 必填 `Cert`（证书内容）与 `Key`（证书私钥内容）：均须使用 PEM 编码格式。
- 必填 `Name`：自定义证书名称，同一用户（账号）下不可重复。名称唯一性直接影响复用决策：同名再次上传会因唯一性约束失败，要么更换名称，要么直接复用已纳管证书的 `CertId`，避免重复上传；用户明确指定的名称仍须逐字保留，不得擅自改名。命名冲突属服务端约束，离线校验无法预先发现，是上传失败的常见排查点。
- 可选 `Lang`（请求与接收消息的语言类型，可用取值未在离线摘要中列出，使用前查询官方 schema，不得凭字段名推断）与 `SourceIp`（请求的源 IP 地址）：仅在有明确需求时启用。
- 三项必填输入均为调用方提供的字符串（通常经 `Ref` 引用参数），不来自 `ALIYUN::CAS::Order` 或其他 CAS 资源的返回值。

最短局部片段（占位符，非完整模板；交付时替换为用户指定的参数名并同步更新引用表达式）：

```json
"Properties": {
  "Cert": { "Ref": "<证书PEM参数名>" },
  "Key": { "Ref": "<私钥PEM参数名>" },
  "Name": { "Ref": "<证书名称参数名>" }
}
```

## 敏感信息处理

`Cert`、`Key` 等敏感内容由调用方经参数提供，不在模板中硬编码真实证书或私钥；私钥参数设置 `NoEcho: true` 避免回显。参数 `Label` 与分组按[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)执行。

## 条件化创建：按环境开关跳过上传

用开关参数决定是否创建证书资源时：

1. 声明 String 开关参数并设置 `AllowedValues`，环境枚举值按任务要求的顺序逐字填写。
2. 在 `Conditions` 中为每个环境值用 `Fn::Equals` 定义条件：第一个操作数 `Ref` 开关参数，第二个操作数为对应环境值。即使某环境值没有资源或输出引用其条件，任务要求声明时仍逐项写入。
3. 资源通过 `Condition` 字段挂载对应条件；依赖该资源的输出（含 `Fn::GetAtt`）必须挂载同一条件，避免条件为假时引用未创建的资源。

条件的最短局部示意（占位符，非完整模板）：

```json
"<条件名>": { "Fn::Equals": [ { "Ref": "<开关参数>" }, "<环境值>" ] }
```

## 输出与下游引用

- 唯一已核实的输出属性是 `CertId`（证书 ID），用 `{"Fn::GetAtt": ["<证书逻辑ID>", "CertId"]}` 获取；其他输出属性名未经官方 schema 确认前不得写入 `Fn::GetAtt`。
- `Ref` 的合法目标是已声明资源、已声明参数或支持的 ROS 伪参数（如 `ALIYUN::StackId`），引用资源时返回其主标识；`Fn::GetAtt` 只能获取已声明资源的合法输出属性，参数与伪参数不能作为被取属性的目标。两者合法目标集合不同，须分别核对，不得混用。
- 所有输出必须定义 `Label`，见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## AssociationProperty 取舍（CAS 参数通用）

参数 `AssociationProperty`（控制台候选值关联）属参数元信息而非资源属性，取值必须有来源，不得猜测；本判断同样适用于 `ALIYUN::CAS::Order` 的参数。

- 共享参数规范要求所有参数添加 `AssociationProperty`，但其高频表无 CAS 条目，离线官方产品摘要也未给出 CAS 参数的任何已核实取值：长文本 PEM 参数（`Cert`、`Key`）与证书名称、枚举开关等短字符串参数均无已核实取值，不得凭字段用途或文本长度推断（如假定长文本对应某个多行输入关联值），也无需为此在本地知识库反复检索。
- 任务或用户未强制要求该元信息时，保留 `Label` 与参数分组、省略 `AssociationProperty`，并在交付说明中注明该值未确认；任务强制要求时，按共享规范调用一次 `aliyun_doc_search(keywords="AssociationProperty <产品名>", category_id=28850)` 确认，仍无法确认则如实标注未确认，不得编造或反复重试。

## 易错边界

- 常见离线错误：`Cert`/`Key` 使用非 PEM 内容、输出的 `Condition` 与所依附资源不一致、`Fn::GetAtt` 写入未确认的属性名；证书名称与已有证书重复则在部署时才失败。
- 用户明确指定的资源逻辑 ID、参数名、输出名与引用表达式必须逐字保留，不得改名、加后缀或用本页占位符名称替代。
- 把 `Order` 的输出当作本资源的输入，或臆造 `CertId` 以外的输出属性，均无官方依据。
- 离线校验只核对模板可解析、必填属性齐全且位于 `Properties` 下、引用目标合法、枚举与条件一致；不验证证书内容有效性、私钥是否匹配、名称是否已被占用，也不证明账号权限或纳管结果。
