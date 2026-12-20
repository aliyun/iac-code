# 创建 SSL 证书的配置与排查（ALIYUN::CAS::SslCertificate）

产品入口：[SSL 证书（CAS）](knowledge://clouds/aliyun/products/cas/cas.md)。本专题覆盖本资源的条件化创建、测试规格分支选择、不可更新字段迁移检查与常见故障排查；读取触发以入口查阅规则为准；本页“待官方核对”只作用于所在字段或分支，不重开入口已核实的必填性、类型与输出。已持有 PEM 证书与私钥只需纳管改用[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)，按品牌、数量、时长与增值服务下单读[申请新证书（证书订单）](knowledge://clouds/aliyun/products/cas/certificate-order.md)。本页结论依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-sslcertificate)；标注待官方核对的项不作为已证实约束。

## 何时采用与依赖

- 直接给定域名列表创建证书：`Domains` 传域名列表，单域名申请也传 1 个域名；创建型语义见入口。
- 与 `ALIYUN::CAS::Order` 的分工：`Order` 按品牌/数量/时长下单，本路径按域名列表创建；两条路径的域名上限、必填要求与输出不得互相套用，订单侧字段见[申请新证书（证书订单）](knowledge://clouds/aliyun/products/cas/certificate-order.md)。调用方明确指定类型时按其指定；官方未给出完整选型对照，不臆造互换规则。
- 依赖调用方输入：域名清单、联系人 `Email`/`Phone`/`Username`（CA 经邮箱发验证邮件、经电话确认信息，`Username` 省略时用最近添加的联系人）；`CompanyName` 官方注记仅适用于申请 OV 证书，DV/EV 分支不为“补齐”传值，注记后续条件截断、其余适用条件待官方核对。`Csr` 可省略，省略时由 SSL 证书服务自动创建 CSR；自带 CSR 须 RSA（密钥长度不小于 2048）或 ECC 算法。域名所有权验证与签发在创建后进行，额度与联系人另行核对，见下文故障排查。

## 影响选型与放行的属性约束

属性均位于资源 `Properties` 下平级声明，无嵌套配置对象，不得凭底层 API/SDK 参数名推断 ROS 层级或约束。必填性、参数类型、绑定与输出以产品入口为准；是否显式传值按调用方要求与分支约束定，不因可选而一律省略。本页只列改变分支或排查结论的约束。

- `Domains`：List；条目上限与参数类型见入口，支持单域名与通配符域名（官方示例截断，完整要求见官方页）。内容只取调用方给定的域名列表（字面量、对应参数或 `Fn::If` 选中列表），按条件为真分支解析后计数。
- `DomainType`：String；枚举 `one`＝单域名、`multiple`＝多域名、`all`＝混合域名，逐字匹配。
- `CertBrand`/`CertType`：已核实取值分别为 `Rapid`、`Globalsign`、`vTrus`、`Wosign`、`Digicert`、`Digicert pro`、`Geotrust`、`CFCA` 与 `DV`、`OV`、`EV`，完整枚举以官方页为准。官方注记提示 `CertType`/`DomainType`/`CertBrand` 有联合指定规则，摘录截断、待官方核对；其他部署模式的条件必选项按官方定义核对。
- `ProductCode`：证书规格；个人测试规格的分支选择见下文[测试规格分支选择](#测试规格分支选择)。生产/商用/多域名分支须显式核对规格与域名类型/数量匹配，不得依赖默认值；规格代码字面不代表域名形态（官方描述 `symantec-dv-1-starter` 为 DV 通配符、`symantec-ov-1-personal` 为 OV 单域名，常见示例），完整取值与匹配规则待官方核对，不得把示例当白名单。
- `ValidateType`：域名所有权验证方式，已核实枚举 `DNS`、`FILE`；`DNS` 为添加 TXT 记录验证，`FILE` 的具体操作摘录未给出，待官方核对。

## 不可更新字段迁移检查

适用于本资源存量栈只改域名/联系人且要保留证书。以下字段允许更新均为否：`CertBrand`、`CertType`、`CompanyName`、`Csr`、`Domains`、`DomainType`、`Email`、`Phone`、`ProductCode`，依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-sslcertificate)。逐字段对照；命中不得按原地更新放行，先确认保留既有证书还是经核验替换/新建，并核对下游 CertificateId/OrderId 指向拟保留资源。缺字段判定、处置决策或下游指向，不提交存量栈变更。未列字段按官方定义核对，不套用上传专题结论。

## 测试规格分支选择

适用于同一中国站模板按条件在三个月免费个人测试证书与十二个月个人测试 pro 证书间选择。`ProductCode` 可选不等于任何分支都可省略：每个条件为真的创建分支先核对站点与所需测试规格，再决定是否显式传值，并按分支解析实际取值（`Fn::If` 选中值或参数实际传值）。依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-sslcertificate)：

- 省略即默认 `digicert-free-1-free`：3 个月个人测试证书（免费版），仅中国站；所需即该规格的分支可省略，调用方以文字指定时仍显式写入，即使等于默认值。
- 十二个月个人测试 pro 不能靠默认获得：该分支须显式传入 `symantec-free-1-free`（12 个月个人测试 pro，仅中国站）；pro 分支依赖默认值等于按 3 个月免费版规格申请，属配置错误，不因分支为真而放行。
- 两种测试规格均仅中国站，其他站点分支不得套用；其他可用规格按官方定义一次核对，不推断。
- 规格核对只及请求配置（决定申请规格），不据此推断签发结果。

按分支取值的最短局部片段，写法依据官方[Fn::If](https://help.aliyun.com/zh/ros/user-guide/function-if)（条件名用调用方给定的名字，真假两值分别按上文核对；省略 `ProductCode` 即落到默认免费版）：

```json
"ProductCode": {"Fn::If": ["<pro 测试分支条件名>", "symantec-free-1-free", "digicert-free-1-free"]}
```

入口选型见[资源选型与依赖](knowledge://clouds/aliyun/products/cas/cas.md#资源选型与依赖)。

## 条件化创建的排查顺序

适用于同一模板按环境开关条件化创建新证书。按顺序离线核对，已核实上限、枚举、输出与绑定直接采用；本节已含本路径所需条件写法，不必为通用开关机制另读上传专题，仅复用已纳管证书 ID 的分支读[上传专题“条件化创建与复用取值”](knowledge://clouds/aliyun/products/cas/certificate-upload.md#条件化创建与复用取值)（其 `CertId` 复用写法不适用于本资源）。依据官方[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)、[Fn::If](https://help.aliyun.com/zh/ros/user-guide/function-if)与[Outputs](https://help.aliyun.com/zh/ros/user-guide/outputs)：String 开关参数设 `AllowedValues`，`Conditions` 用 `Fn::Equals`［`Ref` 开关参数, 环境值］逐个环境值声明条件（要求逐项声明时无引用也写入）；资源挂 `Condition`，`Domains`（及按需 `DomainType`）用 `Fn::If`［条件名, 真值, 假值］按分支取值，真假两值分别按第 2、3 步核对；输出只取本资源 `CertificateId`/`OrderId`：

1. **定分支**：按开关实际取值对照 `Conditions`，确认哪个条件为真、本资源本次是否创建；资源与输出使用同一条件，调用方要求复用现有条件时沿用已声明的条件名，不新建等价条件。条件为假时输出与下游不得无条件 `Fn::GetAtt`/`Ref` 本资源。
2. **核对条件为真分支的域名条目数**：对每个可能为真的分支解析实际域名取值（`Fn::If` 选中列表、参数默认值与实际传值）逐项计数，不只看参数声明或分支名；须满足入口给出的域名条目上限，超限或解析后为空均不得放行，离线无法确定时向调用方确认或标待核对，不默认满足上限；先收敛域名清单、拆分证书或经确认改选其他路径。
3. **核对域名类型枚举与测试规格**：`DomainType` 只取 `one`/`multiple`/`all`，逐字核对，同第 2 步按分支解析实际取值，不只看参数声明；经参数提供且设 `AllowedValues` 时须与官方枚举一致，枚举外即配置错误，不因分支为真放行。涉及测试规格的分支按[测试规格分支选择](#测试规格分支选择)核对站点与显式 `ProductCode`。
4. **组合约束待官方核对**：单域名/多域名/混合与列表长度的搭配规则（如 `one` 是否须恰 1 个、`multiple` 是否须多于 1 个、通配符如何计入）官方摘录未证实，不得当作已证实校验去放行或拦截；涉及时按下方查询入口一次核对。
5. **核对输入绑定与参数类型**：资源 `Type` 用 `ALIYUN::CAS::SslCertificate`（创建型，不得换只读查询型）；参数类型映射、开关参数只作条件操作数、逐字保留调用方绑定、未明确绑定时的命名核对与参数元信息取舍见产品入口[属性取舍与草稿修复](knowledge://clouds/aliyun/products/cas/cas.md#关键约束与查询顺序)。本步只补分支相关核对：逐个资源列属性、调用方参数名、类型、实际参数键与下游引用的映射，检查是否误用另一资源输入（常见把开关参数当域名内容，`Domains` 的合法来源见上文属性约束）；输出通常只有 `Value`。
6. **核对输出属性**：输出按入口已核实的 `CertificateId`/`OrderId` 经 `Fn::GetAtt` 取值，中文描述直接对号；`Ref` 主标识语义未经官方确认。出现类型或输出错误时，按创建与只读查询/纳管资源各自的官方 schema 核对返回属性，不跨资源套属性名（`Certificate` 唯一输出 `CertId`、`Order` 输出未确认），也不把 `CertificateId` 记法一律当作非输出，分工见[证书ID命名易混边界](knowledge://clouds/aliyun/products/cas/certificate-troubleshooting.md#证书ID命名易混边界)。

## 常见故障与配置排查

先分离线配置类与服务端类，按报错类型分诊；对应输入未改变前不重复同一创建操作，重复同模板、切换条件或改属性名不改变约束判定；修正或完成验证后再重试部署。

- **输入参数报错**：按第 5 步逐资源核对调用方的明确绑定、其余参数命名约定与下游引用，检查是否误用另一资源输入（如把开关参数当 `Domains` 内容，或套用 `Order` 的 `DomainCnt`、品牌字段）。
- **类型或输出报错**：按第 6 步核对创建型与只读查询/纳管型各自支持的返回属性，不跨资源套属性名，也不以 `Ref` 代替 `Fn::GetAtt` 取订单 ID（`Ref` 语义未确认）。
- **条件与分支错位**：资源、输出与下游未挂同一条件；条件为真分支域名数超限或枚举外取值；pro 分支误用默认规格（见[测试规格分支选择](#测试规格分支选择)）。
- **服务端类**：按 `ValidateType` 核对域名所有权验证（`DNS` 为添加 TXT 记录，`FILE` 的具体操作待官方核对），核对证书额度与联系人，按 CSR 约束修正自带内容；`ProductCode` 规格与域名类型/数量的匹配判据待官方核对，不臆造。

## 易错边界

- 按品牌名推断 CA：官方把 `CertBrand` 的 `Rapid` 描述为 GeoTrust DV 型证书，其余取值为对应品牌证书；品牌与 `CertType` 验证等级的搭配按官方说明核对，不凭名称假设。
- 离线校验只核对模板可解析、引用目标合法、条件一致、域名条目数与枚举取值；不验证域名所有权、额度、CSR 有效性或签发结果。

## 未确认项的查询入口

本页未列字段、待官方核对的组合/联合规则、规格匹配与通用条件函数，合并为一次[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-sslcertificate)或 ROS `GetResourceType` 查询；仍无法确认时如实标注，不猜测。通用查询纪律见入口[关键约束与查询顺序](knowledge://clouds/aliyun/products/cas/cas.md#关键约束与查询顺序)。
