# 上传并纳管已有证书（ALIYUN::CAS::Certificate）

产品入口：[SSL 证书（CAS）](knowledge://clouds/aliyun/products/cas/cas.md)。本专题覆盖把已持有的 PEM 证书内容与私钥上传到 SSL 证书服务统一管理，适用于第三方签发、自购或续期替换的证书；需要新签发证书时，改用[申请新证书](knowledge://clouds/aliyun/products/cas/certificate-order.md)。

## 何时采用、复用还是同栈创建

- 已持有证书内容、私钥和纳管诉求（例如进入阿里云证书列表、供后续部署使用）时采用本资源；没有证书材料而需要 CA 签发时，不要用本资源替代订单。
- `Name` 是自定义证书名称，同一用户（账号）下不可重复。已有纳管证书能满足下游需求时，优先复用其 `CertId`，避免重复上传同名证书；名称冲突属服务端约束，离线核对无法预先发现。
- 需要新的证书材料随栈创建或删除时，才在栈内创建本资源；已有资源更换证书材料不能原地更新，迁移决策见下文“到期换发与更换证书材料”一节。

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

## 到期换发与更换证书材料

适用于证书到期续期、换发或更换证书材料（新的证书内容与私钥对）；材料不变时不需要换发。新证书材料仍由调用方提供（重新签发或外部 CA 均可），不来自 `ALIYUN::CAS::Order` 的返回值。

### 全部属性不允许更新

依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-certificate#concept-xsc-jmm-4fb)，属性表“允许更新”列逐项为否：

- `Cert`（证书内容，必填）：否。
- `Key`（私钥内容，必填）：否。
- `Name`（证书名称，必填，同账号不可重复）：否。
- `Lang`（可选，消息语言）：否。
- `SourceIp`（可选，请求源 IP）：否。

因此修改证书材料不能按原地更新处理，也不能改旧资源的 `Name` 腾出名称；即使只是把 `Cert`/`Key` 改为引用另一个参数，对已有资源仍是属性值变更。ROS 通用更新语义：

- `UpdateStack` 的 `ReplacementOption` 默认 `Disabled`（不允许替换更新）；修改更新的优先级高于替换更新（[UpdateStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-updatestack)、[CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset)）。
- 更新不支持更新的资源会导致资源栈更新失败，更改集不预检这类问题；失败后 ROS 会尝试把资源回滚到原始状态，回滚只是尝试而非保证，不能把“更新失败会自动恢复”当作既有证书的保护手段（[更改集概览](https://help.aliyun.com/zh/ros/user-guide/change-set-management/)）。
- 显式开启替换更新（API `ReplacementOption: Enabled`，或控制台更新资源栈时“启用”替换更新）后，ROS 删除旧资源再重新创建，资源物理 ID 变化（[替换更新资源](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)）。替换会删除旧证书资源，选择该路径前先完成下方核对清单第 3 项。

### 决策：复用已有证书，还是新建后退役

- **证书材料未变**：继续复用已有 `CertId`，保持资源原样，不为整理模板触碰上述属性，也不重复上传。
- **证书材料已变（推荐路径）**：在栈内以新的逻辑 ID 和同账号下不冲突的新 `Name` 新建上传资源，新旧并存，先切换下游引用再退役旧证书；不要直接修改旧资源的 `Cert`/`Key` 期待原地生效。确需一次更新完成替换时，显式开启替换更新，并接受旧资源被删除、物理 ID 变化；下游一律以新资源的 `CertId` 输出为准，栈外写死旧 `CertId` 的系统不会随栈变化，须单独切换。

### 新旧并存与旧证书保护

- `Name` 同账号不可重复：旧证书退役前，新资源必须用不同名称。`DeletionPolicy: Retain` 只是把旧证书移出栈管理，证书本身仍留在账号内、名称仍被占用；确需沿用旧名称，须先在证书服务中实际删除旧证书，期间会出现证书缺失窗口，默认不推荐。删除后名称能否立即复用属服务端行为，未核实前不要依赖。
- 资源级 `DeletionPolicy`（与 `Type`、`Properties` 平级，不在 `Properties` 内，见[资源](https://help.aliyun.com/zh/ros/user-guide/resources)）：`Retain` 在从栈中移除资源或删除资源栈时保留资源本身，`Delete` 则连同删除。移除分两次更新：先把旧资源的删除策略改为 `Retain`（未设置或为 `Delete` 时必须执行），再从模板移除该资源声明及其输出引用（[从资源栈中移除资源](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)）。
- 栈级删除保护（[启用删除保护](https://help.aliyun.com/zh/ros/user-guide/enable-deletion-protection)）是资源栈级开关，与资源级 `DeletionPolicy` 是两层机制，不能替代旧证书保护核对。
- 未核实项：`Retain` 的已核实语义只覆盖“从栈中移除资源/删除资源栈”，是否同样保护替换更新中的旧证书未核实，选择替换路径前必须先确认，不得臆造云端结果。

### 换发核对清单

1. **新旧名称不冲突**：新 `Name` 不同于旧证书（含经 `Retain` 保留的旧证书）及同账号其他证书；名称占用属服务端约束，离线核对无法预先发现。新 `Cert`、`Key` 为 PEM 编码且材料匹配，匹配性属服务端校验。
2. **下游引用切换顺序**：先创建新上传资源并确认其 `CertId` 输出可用 → 把栈内引用与 Outputs、栈外写死的 `CertId` 切到新证书 → 验证新证书生效 → 再退役旧证书。执行更新前用更改集预览本次更新是否会删除或替换资源（[创建更改集](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)），更改集不预检“资源是否支持更新”，预览通过不代表更新必然成功。
3. **旧证书保护策略核实项**：确认旧资源 `DeletionPolicy` 取值符合预期，需保留时先设 `Retain` 并更新栈、再移除声明；确认所在栈的删除保护状态；替换更新下旧资源的保留行为执行前确认，不要假设 `Retain` 在替换更新中保护旧证书。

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

查询遇到“暂时不可用”、DNS 解析失败等瞬时错误时，先判断是否仍需要该次查询结果：已核实的离线官方材料已完整覆盖本次所需字段时，直接回退使用离线材料，不必为查询而重试；仅当未确认字段仍依赖该查询时，短暂等待后对同一调用重试一次，仍失败则如实记录瞬时失败，回退到已知官方 URL，仍无法确认的字段保持未知。检索失败不能证明产品或 API 不支持，也不能用来补造字段。
