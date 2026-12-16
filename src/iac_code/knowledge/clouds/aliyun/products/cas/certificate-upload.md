# 上传并纳管已有证书（ALIYUN::CAS::Certificate）

返回 [SSL 证书（CAS）产品入口](knowledge://clouds/aliyun/products/cas/cas.md)。

`ALIYUN::CAS::Certificate` 把已签发证书的内容与私钥上传到 SSL 证书服务统一管理，不向 CA 申请新证书；申请新证书改用 `ALIYUN::CAS::Order`，见[申请购买新证书](knowledge://clouds/aliyun/products/cas/certificate-order.md)。官方定义：[ALIYUN::CAS::Certificate](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-certificate#concept-xsc-jmm-4fb)。

## 输入约束与敏感数据

官方资源页属性表共列 `Cert`、`Key`、`Name`、`Lang`、`SourceIp` 五项，必填仅 `Cert`、`Key`、`Name`，`Lang`、`SourceIp` 可选；上传纳管据此补齐全部必填属性即可，无需臆造表外必填项。单资源上传纳管只需本页输入、参数与输出小节；单开关条件化启用再加[按环境启用证书资源](knowledge://clouds/aliyun/products/cas/certificate-conditions.md)的「开关参数与条件」，多环境选路才读其前置判定，新购才读新购专题。已附官方来源的属性事实可直接采用；仅未确认项查官方资源页或 `GetResourceType`。

- `Cert`（证书内容）与 `Key`（证书私钥内容）必填，须使用 PEM 编码格式；排查上传失败时先核对内容是否为合法 PEM。官方资源页对二者的约束列为「无」，但这不等同于承诺任意长度；不要自造与内容不符的 `AllowedValues` 或长度限制，需要校验边界时查官方完整定义。
- `Name` 必填，为自定义证书名称，同一用户（账号）下不可重复，不限于本资源栈：其他栈或控制台上传的同名证书同样会冲突。名称冲突是常见失败点，排查创建失败先确认名称是否已被占用，纳管多张证书时提前规划命名。复用已有证书时优先让下游资源直接引用既有证书的 `CertId`，不在栈内重复上传；确需纳管新内容时再创建本资源，并保证名称不与账号内已有证书重复。
- 官方资源页把 `Cert`、`Key`、`Name`、`Lang`、`SourceIp` 全部列为 `String`（[属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-certificate#concept-xsc-jmm-4fb)），由调用方提供（通常经 `Ref` 引用参数），不来自其他资源的返回值。PEM 长文本不改变属性类型：经参数绑定时参数类型随资源属性用 `String`，不因内容较长或套用「对象/列表用 Json」的一般约定改用 `Json`，也不凭记忆中的其他类型改写官方类型。
- `Lang`（请求与接收消息的语言类型）与 `SourceIp`（请求的源 IP 地址）是描述请求本身的可选元信息，不描述证书内容，无相应需求时可不提供，也不主动补齐默认值；官方未列出 `Lang` 的可用取值，需要时查官方 schema，不得凭字段名猜测。二者与 `Cert`、`Key`、`Name` 列在同一属性表，同属本资源的属性集合，不是模板级全局设置，也不属于其他资源：调用方要求额外传递 `Lang`、`SourceIp` 时，指定的是要绑定的资源属性而非参数名，其参数命名与绑定见下节，不因描述请求本身而豁免命名约定。
- 外部输入经参数提供时，「必填且无默认值」由省略 `Default` 表达：创建栈时未传值且无默认值，ROS 即报错。调用方要求外部输入均为无默认值的必填参数时，`Lang`、`SourceIp` 等可选属性对应的参数同样省略 `Default`，不套用共享参数规范「选填参数 `Default: null`」。`Required` 虽是官方参数属性，但仅影响控制台前端展示、不参与参数验证，不能用来表达或替代必填约束，无明确展示需求时不添加；「必填参数」的文字要求由省略 `Default` 满足，不据此补 `Required`。参数属性定义见 [ROS Parameters 语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。
- `Key` 为敏感数据：由调用方经参数注入，私钥参数设置 `NoEcho: true` 避免控制台与日志回显，不在模板中硬编码明文私钥或真实证书内容。最短私钥参数片段：

```json
"<私钥参数名>": { "Type": "String", "NoEcho": true }
```

## 参数绑定、命名与元信息取舍

- 外部输入逐项绑定到本资源属性：参数名与类型按调用方明确约束和官方资源定义核对，不套用另一资源的输入名、类型或返回属性。调用方命名约定覆盖本资源全部经参数绑定的属性，`Lang`、`SourceIp` 等可选请求元信息不豁免。
- 参数名复核：调用方明确给出的参数名原样保留；未单独指定的按调用方命名约定命名，不因属性可选或描述请求本身而把属性名直接当参数名。逐项核对 `Properties` 中的 `Ref` 指向按约定命名后的参数，避免资源属性引用到错误输入。
- `AssociationProperty` 是 `Parameters` 下对应参数定义内的元信息（控制台候选值关联），不是资源属性，取值必须有官方来源：CAS 的 PEM 长文本参数（`Cert`、`Key`）与证书名称、环境开关等短字符串参数，官方文档均未给出可用关联取值，不得凭字段用途或文本长度推断（如假定长文本对应多行输入关联值）。通用参数规范要求所有参数添加时也不得编造：无明确需求时省略并如实说明该值未确认；需要确认时查 ROS 官方参数文档中对应产品的 `AssociationProperty` 说明，仍无法确认则标注未确认。
- 参数 `Label` 与分组：调用方限定字段范围时一并省略，`AssociationProperty`、选填参数 `Default: null` 等共享默认同样不添加；无字段限制时再按 [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md) 补齐。必填且无默认值的表达与私钥 `NoEcho` 见上节，输出字段范围见下节，条件化组织见[按环境启用证书资源](knowledge://clouds/aliyun/products/cas/certificate-conditions.md)。

## 输出与条件化引用

- 官方资源页列出的输出属性只有 `CertId`（证书 ID），用 `Fn::GetAtt` 获取，不得写入其他未在官方文档出现的属性名。需求要求读取证书 ID 返回属性时，用 `Fn::GetAtt` 取 `CertId`，不要用 `Ref` 资源自身或输入参数替代。最短输出片段（仅含必需的 `Value`）：

```json
"<证书ID输出名>": { "Value": { "Fn::GetAtt": ["<证书逻辑ID>", "CertId"] } }
```

- 通用 ROS 中 `Ref` 可引用已声明资源，但本资源官方摘录只核实 `CertId` 返回；不要把 `Ref` 资源自身当作已核实的证书 ID 输出。若需求明确要求其他引用形式，先核对该资源官方定义。
- 创建资源与只读查询资源的返回属性须分别按各自官方页核对；若改用查询类资源，不能把查询输出当作本创建资源的输出（`Order` 的输出边界见[申请购买新证书](knowledge://clouds/aliyun/products/cas/certificate-order.md)）。
- 输出字段范围以调用方约束为准：官方 [ROS Outputs 语法](https://help.aliyun.com/zh/ros/user-guide/outputs)中仅 `Value` 必需，`Label`、`Description` 为可选展示元信息，并非 schema 必填。共享最佳实践「所有输出变量必须定义 Label」只是默认建议；调用方明确要求「仅使用要求的字段、不另加元数据」时，输出只保留被要求的字段（通常仅 `Value`），省略 `Label`、`Description`，不得把通用最佳实践当作必填字段额外添加。无字段限制时再按共享规范补 `Label`。
- 资源按环境条件化创建时，`CertId` 输出的条件挂载与分支切换见[按环境启用证书资源](knowledge://clouds/aliyun/products/cas/certificate-conditions.md)。

## 变更与轮换的适用边界

上传纳管适用于把一组已有证书材料**首次添加为新的证书记录**。官方资源页明确 `Cert`（证书内容）、`Key`（私钥）、`Name`（名称）及可选的 `Lang`、`SourceIp` 全部「允许更新＝否」：已纳管证书不能靠修改模板参数原地更新，到期续期或私钥轮换都不是「改参数重新部署」就能生效的，仅改 `Name`、`Lang` 或 `SourceIp` 也不例外。官方依据：[ALIYUN::CAS::Certificate](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-certificate#concept-xsc-jmm-4fb)。资源页只标注「允许更新＝否」，未说明修改这些属性时 ROS 会替换资源还是直接报错；需要确认时查 ROS 更新栈相关官方文档或 `GetResourceType`，不得据此推断可原地更新或自动替换（该行为未确认）。

续期材料的来源决定走哪条路径：已从 CA 拿到续期后的证书内容与私钥、只需纳管时用本资源；仍需向 CA 重新签发时改用 `ALIYUN::CAS::Order`（见[申请购买新证书](knowledge://clouds/aliyun/products/cas/certificate-order.md)）。本资源只把已有材料上传纳管，不产生新签发。

续期或私钥轮换时按以下顺序判定：

1. **先按环境判断沿用还是纳管新内容**：逐环境确认是否仍需这张证书、是否必须更换内容；沿用既有证书即可满足时不新建资源。
2. **沿用既有证书**：下游资源与条件化输出继续引用既有证书的 `CertId`，不重复上传、不改动名称。既有证书由本栈声明时，沿用即保持该资源及其参数绑定原样不动；既有 ID 来自栈外时按调用方输入传递，不要引用本栈未创建的资源。
3. **纳管新内容**：每个需要新内容的环境分支新建 `ALIYUN::CAS::Certificate`，`Name` 必须是不与同一用户下已有证书（含将被替换的旧证书）重复的**新名称**，沿用旧名称会触发唯一性冲突而创建失败；新建前先确认新名称在账号内未被占用。`Cert`、`Key` 提供新的 PEM 材料，`Lang`、`SourceIp` 仍按需。续期或轮换后的 PEM 只能绑定到**新建的**资源声明，不要回填到已纳管证书的原资源参数——那是对不可更新属性的更新尝试，不是轮换；旧资源声明是保留还是移除须显式决定，移除对已纳管证书的影响先核对 ROS 更新栈的官方说明，不得当作自动替换。
4. **切换下游引用与条件化输出**：新建分支的下游引用与输出改指新证书的 `CertId`（`Fn::GetAtt`，不得 `Ref` 资源自身或用输入参数替代新资源返回值）；沿用分支继续引用既有 `CertId`。输出存在条件、`Fn::If` 选值与逐分支回读见[按环境启用证书资源](knowledge://clouds/aliyun/products/cas/certificate-conditions.md)。
5. **不假定旧证书被自动替换或清理**：官方资源页只说明添加证书与属性不可更新，未承诺新建会自动替换、删除或清理旧证书；切换期新旧证书可能并存。旧证书是否保留、停用或清理须显式决定，并按 ROS 更新栈与证书服务官方说明核对影响，模板不隐式完成。

## 易错边界

- 上传纳管不会自动把证书部署到负载均衡、CDN 等下游服务；下游绑定属其他产品资源，须按其各自定义声明。
- 模板静态校验不验证 PEM 内容是否真实有效、名称是否已被占用；这类错误只在服务端实际创建时暴露。
- 输入参数异常时，逐个资源核对调用方明确绑定的属性、其余参数的命名与类型、下游引用目标，检查是否误用另一资源的输入。本资源与 `ALIYUN::CAS::Order` 的输入字段不通用：本资源收已有证书材料 `Cert`/`Key` 与名称 `Name`（可选 `Lang`/`SourceIp`），`Order` 收申请规格 `CertBrand`/`CertType` 等（见[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-order)），不得互相套用字段名，完整属性以各自官方资源页为准。
