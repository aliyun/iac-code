# 上传并纳管已有证书（ALIYUN::CAS::Certificate）

产品入口：[SSL 证书（CAS）](knowledge://clouds/aliyun/products/cas/cas.md)。本专题覆盖把已持有的 PEM 证书内容与私钥上传到 SSL 证书服务统一管理，适用于第三方签发、自购或续期替换的证书；需要新签发证书时，改用[申请新证书](knowledge://clouds/aliyun/products/cas/certificate-order.md)。

## 何时采用、复用还是同栈创建

- 已持有证书内容、私钥和纳管诉求（例如进入阿里云证书列表、供后续部署使用）时采用本资源；没有证书材料而需要 CA 签发时，不要用本资源替代订单。
- `Name` 是自定义证书名称，同一用户（账号）下不可重复。已有纳管证书能满足下游需求时，优先复用其 `CertId`，避免重复上传同名证书；名称冲突属服务端约束，离线核对无法预先发现。
- 需要新的证书材料随栈创建、更新或删除时，才在栈内创建本资源。

## 输入约束

以下约束依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-certificate#concept-xsc-jmm-4fb)。属性均位于资源 `Properties` 下，为平级字段，无嵌套配置对象或列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级：

- 必填 `Cert`：证书内容，须使用 PEM 编码格式；非 PEM 内容是常见配置错误。
- 必填 `Key`：证书私钥内容，须使用 PEM 编码格式。
- 必填 `Name`：自定义证书名称，同一用户下不可重复。
- 可选 `Lang`：请求与接收消息的语言类型；可用取值未在离线摘要中列出，启用前按“官方 schema 查询与离线回退”确认，不得凭字段名推断。
- 可选 `SourceIp`：请求源 IP 地址，仅在明确需要指定来源时填写。

三项必填输入由调用方提供，通常经 `Ref` 引用参数；它们不来自 `ALIYUN::CAS::Order` 或其他 CAS 资源。最短局部示意（占位符，非完整模板）：

```json
"Properties": {
  "Cert": { "Ref": "<证书PEM参数名>" },
  "Key": { "Ref": "<私钥PEM参数名>" },
  "Name": { "Ref": "<证书名称参数名>" }
}
```

## 敏感信息与参数元数据

- `Cert`、`Key` 不在模板中硬编码；经参数注入，私钥参数设置 `NoEcho: true` 防止回显。参数 `Label`、分组和 `NoEcho` 的通用规范见[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- 参数 `AssociationProperty`（控制台候选值关联）属参数元数据而非资源属性，本节取舍同样适用于 `ALIYUN::CAS::Order` 的参数：共享参数规范高频表与已核实 CAS 材料均未给出 PEM 长文本、证书名称或开关参数的可用取值，不得凭文本长度或字段用途推断。没有明确控制台关联需求且无已核实取值时省略；确需启用时，用一次 `aliyun_doc_search(keywords="AssociationProperty <产品名>", category_id=28850)` 查询官方资料，仍无法确认则保留未确认状态，不编造、不反复重试。

## 条件化创建与输出

用开关参数决定是否上传时：

1. 声明 String 参数并按业务环境顺序设置 `AllowedValues`。
2. 在 `Conditions` 中为每个环境值声明条件：`Fn::Equals` 的第一个操作数 `Ref` 开关参数，第二个操作数为对应环境值。最短局部示意（占位符，非完整模板）：

```json
"<条件名>": { "Fn::Equals": [ { "Ref": "<开关参数>" }, "<环境值>" ] }
```

3. 证书资源通过 `Condition` 挂载对应条件；依赖该资源的输出也必须挂载同一条件，避免条件为假时引用未创建资源。

唯一已核实的输出属性是 `CertId`（证书 ID），用 `{"Fn::GetAtt": ["<证书逻辑ID>", "CertId"]}` 获取；其他属性名未经官方 schema 确认前不得写入 `Fn::GetAtt`。`Ref` 可引用已声明参数、资源或支持的伪参数，`Fn::GetAtt` 只能获取已声明资源的合法输出属性，两者目标集合不同，须分别核对；条件函数与开关参数写法见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 使用前核对与易错边界

- `Type` 为 `ALIYUN::CAS::Certificate`；`Cert`、`Key`、`Name` 必填且平级位于 `Properties` 下，`Cert`/`Key` 使用 PEM。
- `Fn::GetAtt` 只写 `CertId`；条件化创建时，资源与依赖其输出的 Outputs 使用同一 `Condition`，不能用省略必填属性表达跳过。
- 不把 `Order` 的输出当作本资源输入；若同一栈包含 `ALIYUN::CAS::Order`，除非业务明确要求顺序，否则二者可并列创建，`DependsOn` 只表达创建顺序，不制造官方未定义的数据依赖。
- 证书与私钥有效性、二者是否匹配、名称是否已被占用，属服务端部署阶段校验，离线结构与取值核对不能替代，也不证明账号权限或纳管结果。

## 官方 schema 查询与离线回退（CAS 通用）

查询顺序：

1. 先读本产品入口和对应专题，复用已核实约束。
2. 再查共享 ROS 规范页：[模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)、[参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
3. 仍未确认的字段，用 ROS `GetResourceType` 查询目标资源 schema，例如 `product=ros`、`action=GetResourceType`、`detail=full`；或用 `aliyun_doc_search` 检索官方文档。
4. 仍无法确认的字段保持未知，不得把猜测写入配置或说明。

查询遇到“暂时不可用”、DNS 解析失败等瞬时错误时，短暂等待后对同一调用重试一次；仍失败则如实记录瞬时失败，并回退到已核实的离线官方材料与已知官方 URL。检索失败不能证明产品或 API 不支持，也不能用来补造字段。
