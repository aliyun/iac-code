# 上传并纳管已有证书（ALIYUN::CAS::Certificate）

产品入口：[SSL 证书（CAS）](knowledge://clouds/aliyun/products/cas/cas.md)。本专题覆盖把已持有的 PEM 证书内容与私钥上传纳管，适用于第三方签发、自购或续期替换的证书；需要下单申请/购买新证书时见[申请新证书](knowledge://clouds/aliyun/products/cas/certificate-order.md)；需要由栈创建 SSL 证书并选择 CSR 来源时见[创建 SSL 证书](knowledge://clouds/aliyun/products/cas/ssl-certificate-create.md)。选型、迁移判断链、输出写法、敏感参数与条件挂载规则以入口为准，本页只补充输入细节与操作决策。

## 输入约束

必填/可选、类型、PEM 编码与名称唯一等字段约束见[产品入口](knowledge://clouds/aliyun/products/cas/cas.md)的核心选型（依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-certificate#concept-xsc-jmm-4fb)），此处只补充会改变配置或排查结论的细节：

- `Cert`/`Key` 非 PEM 内容是常见配置错误。
- `Lang` 官方摘要约束列为“无”，未给出枚举：调用方未指定取值限制时按普通 String 参数传入，不自行补 `AllowedValues`、不凭字段名推断取值；确需枚举时查官方资源页。
- `SourceIp` 仅在明确需要指定请求来源时填写。
- `Lang`、`SourceIp` 只是请求输入，不在返回值中，不得对其写 `Fn::GetAtt`。

各输入经 `Ref` 绑定调用方参数（可选两项按需传入；路径独立与绑定核对规则见入口）。最短局部示意（占位符，非完整模板）：

```json
"Properties": {
  "Cert": { "Ref": "<证书PEM参数名>" },
  "Key": { "Ref": "<私钥PEM参数名>" },
  "Name": { "Ref": "<证书名称参数名>" }
}
```

## 参数字段与元数据取舍（CAS 通用）

本节适用于 `Certificate`、`SslCertificate`、`Order` 的参数定义，依据[ROS 模板语法·Parameters](https://help.aliyun.com/zh/ros/user-guide/overview-10)。

- **必填性看 `Default`**：创建资源栈时若未传入某参数，ROS 检查模板是否定义 `Default`，有则用默认值、没有则报错。因此“无默认值的必填参数”就是只声明 `Type` 与调用方要求的约束字段、不写 `Default`；给必填参数补 `Default` 会让它变成可省略输入。
- **`Required` 不是必填开关**：官方参数表确有可选字段 `Required`（设定参数是否必填），但明确说明它“仅在前端体现效果，并不影响参数的验证”。它只改变控制台展示，不产生校验约束，也不能替代省略 `Default`。调用方要求“只用指定字段、不加元数据”时写 `Required: true` 属于多加展示字段，回读参数定义时应删除，必填语义仍由无 `Default` 承担。
- **约束字段按调用方要求写**：`AllowedValues` 只列调用方指定且与官方资源定义一致的取值；私钥、PEM 内容与调用方要求保护的 Json 输入用 `NoEcho: true`；未要求的 `AllowedPattern`、长度/数值范围等不自行补。
- **展示与关联字段按需**：`Description`、`Label`、`AssociationProperty`、`AssociationPropertyMetadata` 属参数元数据而非资源属性。共享参数规范高频表与已核实 CAS 材料均未给出 PEM 长文本、证书名称或开关参数的可用关联取值，不得凭文本长度或字段用途推断。确需启用时用一次 `aliyun_doc_search(keywords="AssociationProperty <产品名>", category_id=28850)` 查询官方资料，仍无法确认则保留未确认状态，不编造、不反复重试。参数字段规范另见[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

最短局部示意（占位符，非完整模板）：必填开关参数与必填 Json 输入参数各自只保留必要字段，均无 `Default`、无 `Required`。

```json
"<开关参数名>": { "Type": "String", "AllowedValues": ["<值1>", "<值2>"] },
"<Json输入参数名>": { "Type": "Json", "NoEcho": true }
```

## 条件化创建与输出

- 开关参数类型、条件声明、`Fn::Equals` 操作数顺序与资源/Outputs 同条件挂载的写法以[产品入口](knowledge://clouds/aliyun/products/cas/cas.md)的“关键边界”为准；更多结构细节见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- `CertId` 为唯一已核实输出属性，写法与核对规则见入口核心选型，此处不重复。`Ref` 可指向已声明参数、资源或支持的伪参数，`Fn::GetAtt` 只能取已声明资源的合法输出属性，两者目标集合不同，须分别核对。

## 更新语义与替换路径

新证书材料仍由调用方提供（重新签发或外部 CA 均可）。迁移判断链以[产品入口](knowledge://clouds/aliyun/products/cas/cas.md)为准，以下仅补充 ROS 通用更新语义：

- `UpdateStack` 的 `ReplacementOption` 默认 `Disabled`（不允许替换更新），修改更新优先级高于替换更新（[UpdateStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-updatestack)、[CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset)）。
- 更新不支持更新的资源会导致资源栈更新失败，更改集不预检这类问题；失败后 ROS 会尝试把资源回滚到原始状态，回滚只是尝试而非保证，不能把“更新失败会自动恢复”当作既有证书的保护手段（[更改集概览](https://help.aliyun.com/zh/ros/user-guide/change-set-management/)）。
- 确需一次更新完成替换时显式开启替换更新（API `ReplacementOption: Enabled`，或控制台更新资源栈时“启用”），ROS 删除旧资源再重新创建，资源物理 ID 变化（[替换更新资源](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)）。替换会删除旧证书资源，选择该路径前先完成下方退役核对。

## 旧证书退役与保护

- 资源级 `DeletionPolicy` 与 `Type`、`Properties` 平级，不在 `Properties` 内（[资源](https://help.aliyun.com/zh/ros/user-guide/resources)）：`Retain` 在从栈中移除资源或删除资源栈时保留资源本身，`Delete` 连同删除。入口两步移除操作的依据：[从资源栈中移除资源](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)；旧资源未设置删除策略或为 `Delete` 时，第一步必须执行。
- 执行更新前用更改集预览本次更新是否会删除或替换资源（[创建更改集](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)）；更改集不预检“资源是否支持更新”，预览通过不代表更新必然成功。同时确认旧资源 `DeletionPolicy` 取值与所在栈的删除保护状态：栈级删除保护（[启用删除保护](https://help.aliyun.com/zh/ros/user-guide/enable-deletion-protection)）是资源栈级开关，与资源级 `DeletionPolicy` 是两层机制，不能替代旧证书保护核对。
- 确需沿用旧名称时，须先在证书服务中实际删除旧证书，期间会出现证书缺失窗口，默认不推荐；删除后名称能否立即复用属服务端行为，未核实前不要依赖。

## 易错边界

- 证书与私钥有效性、二者是否匹配、名称是否已被占用属服务端部署阶段校验，离线结构与取值核对不能替代，也不证明账号权限或纳管结果。
- 本资源没有 `Csr` 输入，CSR 自备/自动创建的分支属于证书申请环节，见[创建 SSL 证书](knowledge://clouds/aliyun/products/cas/ssl-certificate-create.md)；不要把另一资源的输入误加到本资源。
- 本专题字段约束仅适用于 `ALIYUN::CAS::Certificate`，不据此改写其他 CAS 资源或其他产品的既有配置。

## 官方 schema 查询与离线回退（CAS 通用）

查询顺序：先复用入口与专题的已核实约束（规则见入口关键边界）→ 再查共享 ROS 规范页（[模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)、[参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)）→ 仍未确认的字段用 ROS `GetResourceType` 查询目标资源 schema（例如 `product=ros`、`action=GetResourceType`、`detail=full`），或用 `aliyun_doc_search` 检索官方文档 → 仍无法确认的字段保持未知，不把猜测写入配置或说明。

查询失败先分类再决定重试：`web_fetch` 等抓取出现 DNS 解析失败（如 `Temporary failure in name resolution`）通常是执行环境无外网，不是文档缺失或字段不存在，重试同一抓取通常无效，直接转离线；“暂时不可用”、限流等服务侧瞬时错误才值得短暂等待后对同一调用重试一次。两类都先判断是否仍需要该次查询结果：入口与专题的已核实约束覆盖本次所需字段时直接离线定稿，不发起也不重试查询；仅当未确认字段仍依赖该查询时才重试一次，仍失败则如实记录失败、回退到已知官方 URL 作为查询入口，字段保持未知。检索失败不能证明产品或 API 不支持，也不能用来补造字段。
