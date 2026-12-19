# 上传并纳管已有证书（ALIYUN::CAS::Certificate）

产品入口：[SSL 证书（CAS）](knowledge://clouds/aliyun/products/cas/cas.md)。本资源把调用方已持有的 PEM 证书与私钥上传纳管，不发起新签发；本页用于多环境分支、条件化、敏感输入、可选请求元数据边界与复用细节，单资源上传且产品入口已列全字段时不必读取本页。需要新证书见[申请新证书（证书订单）](knowledge://clouds/aliyun/products/cas/certificate-order.md)。配置草稿未解析、误绑定、条件错位或运行期上传失败时，读[证书配置与故障排查](knowledge://clouds/aliyun/products/cas/certificate-troubleshooting.md)。本页列出的五项属性、必填/类型/不可更新、同账号同名约束与 `CertId` 输出已按官方资源定义核实；先以本页作答，官方 URL 仅记录来源，仅本页未列或标注未确认的项才在最后查询。

## 多环境前置检查与查阅路径

适用于同账号多环境按开关部分上传、部分复用已有证书。先按顺序确定分支与名称，再设计条件、输出与下游取值；漏掉前置判定容易把应复用的环境仍挂上传条件，因同账号同名证书冲突创建失败。查阅纪律：步骤中标注“本页可答”的项直接使用；只有出现下文“仅未确认项才定向查询”所列内容，才在流程最后做一次查询，不要先打开官方页或并行查询。

1. **逐环境确认材料**：已持有可上传的 PEM 证书内容与私钥、且业务确实要新建纳管记录的环境，才进入上传分支；材料不全或目标是继续使用已纳管证书的环境，进入复用分支；未持有材料且需要新证书时改用 `ALIYUN::CAS::Order`，不要为“补齐”必填属性而臆造输入。本步本页可答：`Cert`、`Key`、`Name` 必填且均为 String，`Cert`/`Key` 须 PEM；是否持有材料由调用方输入决定，不是 schema 查询。
2. **核对账号内名称占用**：`Name` 唯一性是同一用户（账号）级约束，不以栈、环境或资源逻辑 ID 分隔。本页可确认该约束，但不能列出账号内既有名称；是否同名须由调用方账号侧记录或实际查询结果确认。未确认实际同名前不要把该环境定为上传分支。本步本页可答：`Name` 必填、String 且同账号唯一；实际占用状态不走字段 schema 查询。
3. **定名与取值来源**：上传环境各用互不相同的名称；复用环境改用既有证书 ID，不要再安排同名上传。调用方指定的名称逐字保留，只有调用方允许时才改名；复用环境须实际传入既有 `CertId`。本步本页可答：唯一输出是 `CertId`，复用分支传入既有 ID 并用同一条件的 `Fn::If` 取值；参数绑定与命名核对见“资源输入与敏感信息”。
4. **再设计模板**：分支与名称确定后，才按下文“条件化创建与复用取值”编写开关、`Conditions`、资源 `Condition`、输出与下游引用，不要用条件表达式倒推业务分支。本步本页可答：五项属性均不允许更新，条件化创建与复用取值规则见下文。

**以上结论本页可直接作答**：需要按资源定义核对或读取实际返回属性时，先采用本页结论，不为已核实字段打开官方页、调用 `GetResourceType` 或重读通用 ROS 页。

**仅未确认项才定向查询**：本页未列约束的可选字段定值、`Ref` 主标识语义、本页未列字段；官方资源定义未列出 `CertId` 以外的输出属性，不要为输出命名差异另查。其他产品的 `CertificateId` 记法按[证书配置与故障排查“证书ID命名易混边界”](knowledge://clouds/aliyun/products/cas/certificate-troubleshooting.md#证书ID命名易混边界)对号入座，不属未确认项。查询入口为[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-certificate#concept-xsc-jmm-4fb)或 ROS `GetResourceType`，同一资源合并一次查询；账号库存状态不走字段 schema 查询。

## 可选请求元数据与证书生效条件的边界

适用于同账号多环境已按开关条件化上传或复用，并且想按环境设置 `Lang` 或 `SourceIp` 的场景。依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-certificate#concept-xsc-jmm-4fb)，`Lang` 与 `SourceIp` 均为可选 String 且不允许更新：`Lang` 指定请求和接收消息的语言类型，`SourceIp` 指定请求的来源 IP 地址。二者只描述本次请求的元数据，不改变证书内容、域名、部署范围或生效状态。

- 无调用方明确要求时可省略，不因“可选字段需补齐”而臆造默认值；官方约束列为“无”，未给出枚举或范围，不得把常见示例当作完整白名单。
- 调用方明确要求按环境取值时，才经 String 参数逐项逐环境透传，不硬编码；二者仍只影响本次请求元数据，不得据此改写 `Conditions` 或期待云端限制效果。
- 不得把 `SourceIp` 推断为证书访问白名单、部署范围或生效开关，也不得把 `Lang` 推断为证书内容或域名属性。
- 条件分支仍按证书材料、账号内同名占用与复用目标判定；是否创建或复用由模板 `Conditions`、资源 `Condition` 与输出/下游引用的一致性决定，不能以这两个字段会改变证书生效范围为前提设计分支、输出或下游引用。

## 资源输入与敏感信息

属性均位于资源 `Properties` 下，为平级字段，无嵌套配置对象或列表项，不得凭字段名或 API/SDK 参数推断 ROS 层级。

- 必填 `Cert` 与 `Key`：证书内容与私钥内容，均须 PEM 编码；经调用方参数注入并逐属性核对 `Ref` 绑定，不硬编码。`NoEcho` 按调用方或安全要求逐项执行：明确要求防回显的敏感参数（如私钥）设 `NoEcho: true`；要求所有证书材料防回显时，`Cert` 与 `Key` 都设置。不要硬编码，也不要凭该取舍补写其他参数元信息。
- 必填 `Name`：自定义证书名称，同账号不可重复；多环境都上传时各用不同名称。名称冲突属服务端约束，离线校验查不出，部署时才暴露。
- 可选 `Lang` 与 `SourceIp`：语义、可省略条件与生效边界见[可选请求元数据与证书生效条件的边界](#可选请求元数据与证书生效条件的边界)；本节只保留操作规则：有明确需求时经 String 参数透传，不硬编码，也不据此改变条件分支。
- 五项属性均不允许更新；更换证书内容、私钥或名称须新建纳管记录并更新引用，换发或迁移也按此新建路径处理，不能原地更新原资源。
- `Cert`、`Key`、`Name` 不来自 `ALIYUN::CAS::Order` 或其他 CAS 资源返回值；官方未确认直接属性依赖，不得臆造跨资源 `Fn::GetAtt`。

输入参数与资源属性逐项绑定：`Cert`、`Key`、`Name`、`Lang`、`SourceIp` 各自引用调用方为对应内容提供的参数；开关参数只用于条件操作数，不得充当业务内容来源。出现输入参数错误时，先列属性、调用方参数名、类型、实际参数键与下游引用的映射，逐个资源核对明确绑定、既有命名约定与下游引用，检查是否误用了另一资源输入。

## 条件化创建与复用取值

本节覆盖开关参数、`Conditions`、资源 `Condition`、`Fn::If` 与条件输出，不必另读通用条件页，未列内容再查。用同一开关同时决定“是否创建上传资源”和“证书 ID 从哪里取”，依据官方[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)、[Fn::If](https://help.aliyun.com/zh/ros/user-guide/function-if)与[Outputs](https://help.aliyun.com/zh/ros/user-guide/outputs)：

1. 声明 String 开关参数并设置 `AllowedValues`；在 `Conditions` 中为每个环境值用 `Fn::Equals` 定义条件，操作数顺序为 `Ref` 开关参数、环境值。需求要求逐项声明时，即使某条件暂无引用也写入。
2. 上传资源通过 `Condition` 挂载对应条件；条件为假时资源不创建，输出与下游不得无条件 `Fn::GetAtt`/`Ref` 该资源，否则引用目标不存在而部署失败。
3. 复用环境需要证书 ID 时，声明 String 参数承载既有 `CertId` 并由调用方实际传值；输出不挂 `Condition`，`Value` 用同一条件的 `Fn::If`：真值用 `Fn::GetAtt` 取新建资源 `CertId`，假值 `Ref` 既有 ID 参数。同模板下游使用同一表达式；模板外消费方读取输出，`Ref` 不能指向输出。
4. 仅上传分支需要输出时，输出项挂与资源相同的 `Condition`；复用分支此时不得再引用该输出或资源。

`Fn::If` 操作数为 `[条件名, 真值, 假值]`，条件名须已定义；只使用 `CertId`。条件、既有 ID 参数、输出与下游引用须四处一致。

## 输出、引用与参数元信息

- 唯一输出是 `CertId`，用 `{"Fn::GetAtt": ["<证书逻辑ID>", "CertId"]}`；官方资源定义未列出其他输出属性，不要凭命名差异另写。
- `Ref` 返回本资源主标识的语义未经官方资料确认；需要证书 ID 时用 `Fn::GetAtt` 取 `CertId`，两者不得混用。
- `Label`、分组等参数元信息仅在需求或共享规范明确要求时补充；调用方限定参数键集合时，只保留要求的键（如 `Value`、`NoEcho`、`Condition`），不额外添加元信息，也不为这一取舍读取通用 ROS 页。相关边界见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)与[参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- 参数“必填且无默认值”以省略 `Default` 表达：未传值且无 `Default` 时创建报错；`Required` 仅影响前端展示、不影响参数校验，不为表达必填而添加。本节未列出的键不凭语义补写；`Type` 之外的键（如 `NoEcho`、`AllowedValues`、`Label`）仅在需求要求或共享规范适用时写入，需求强制而语义未明时才查[参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)或[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。
- `AssociationProperty` 属参数元信息且必须有来源。已核实 CAS 取值见[证书配置与故障排查“证书ID命名易混边界”](knowledge://clouds/aliyun/products/cas/certificate-troubleshooting.md#证书ID命名易混边界)；上传材料、名称、开关等参数没有对应取值，不得凭用途或长度推断，需求未强制时省略，强制时查一次，仍无法确认则如实标注。

## 易错边界

- 用户指定的资源逻辑 ID、参数名、输出名与引用表达式必须逐字保留，不得改名、加后缀或用本页占位符替代。
- 把 `Order` 输出当本资源输入、臆造 `CertId` 以外输出、跳过前置分支判定直接写条件，均无依据。
- 离线校验只核对模板可解析、必填属性齐全且位于 `Properties` 下、引用目标合法、条件一致；不验证 PEM 有效性、私钥匹配、账号内名称占用、权限或纳管结果。
