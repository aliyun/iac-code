# SSL 证书（CAS）ROS 产品参考

本页地址：`knowledge://clouds/aliyun/products/cas/cas.md`。适用于阿里云 SSL 证书（SSL Certificates，产品代码 cas）原生 ROS 模板的生成、修改与离线校验，覆盖 `ALIYUN::CAS::Order` 与 `ALIYUN::CAS::Certificate` 两种资源类型。示例仅演示这两种资源的组合，不代表 CAS 仅有这两种资源类型，场景选择也不构成产品全局限制；其他资源以官方 ROS 资源目录为准。字段约束依据官方资源定义（GetResourceType 属性摘要与官方文档页，见文末来源）核实；摘要截断、未列出的字段及版本差异，以查询目标官方 schema 为准。本页仅覆盖模板生成与离线校验知识，不宣称证书库存、账号权限、实际部署或运行时健康已验证。

## 导航

- [已有证书上传与 CLI 排障](knowledge://clouds/aliyun/products/cas/certificate-upload.md)（`UploadUserCertificate`、命令无法识别、版本选择）
- [产品知识导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：模板结构、条件部署、`DependsOn`、Outputs 的 `Label` 要求
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：`AssociationProperty`、`NoEcho`、`Label`、参数分组

## 资源概览与相互关系

| 资源类型 | 用途 | 必填属性 | 已核实输出 |
| --- | --- | --- | --- |
| `ALIYUN::CAS::Order` | 证书订单：按品牌、证书类型等向 CA 申请/购买新证书 | `CertBrand`、`CertType` | 离线摘要未枚举 `Fn::GetAtt` 属性名，使用前查官方 schema |
| `ALIYUN::CAS::Certificate` | 上传已有证书（PEM 内容与私钥）纳入统一管理 | `Cert`、`Key`、`Name` | `CertId` |

- 两者是相互独立的路径：`Order` 面向申请新证书，`Certificate` 面向上传/纳管已有证书内容；可在同一模板中并列声明，组合完成“证书申请 + 统一管理”的典型场景。
- `Certificate` 的必填输入 `Cert`、`Key`、`Name` 均为调用方提供的字符串（通常经 `Ref` 引用参数），不来自 `Order` 的返回值；官方定义未给出两者间已确认的直接属性依赖，不得臆造跨资源 `Fn::GetAtt`（如让 `Certificate` 引用 `Order` 的输出）。
- 如需把 `Order` 的签发结果传给下游资源，先经官方 schema 确认其输出属性名，不得臆测。
- 两资源无依赖时可并行创建；需要执行顺序时用 `DependsOn` 或引用关系表达。

## ALIYUN::CAS::Order 字段约束

属性均位于资源 `Properties` 下，为平级字段，无嵌套配置对象或列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级。

| 属性 | 类型 | 必填 | 约束（官方 AllowedValues / Range） |
| --- | --- | --- | --- |
| `CertBrand` | string | 是 | 枚举：`Rapid`、`Globalsign`、`vTrus`、`Wosign`、`Digicert`、`Digicert pro`、`Geotrust`、`CFCA` |
| `CertType` | string | 是 | 枚举：`DV`、`OV`、`EV` |
| `DomainCnt` | integer | 否 | 证书包含的域名数量，范围 1–500 |
| `DomainType` | string | 否 | 枚举：`one`、`all`、`multiple` |
| `Period` | integer | 否 | 证书服务时长（单位：年），范围 1–3 |
| `Service` | string | 否 | 是否开通其他服务，枚举：`VipProduct`、`NoNeed`、`ExpeditedProduct`、`DeployProduct`、`SM2DeployProduct` |

条件与未覆盖项：

- 枚举值须逐字填写（含大小写与空格），如 `Digicert pro`；AllowedValues 之外的写法无效。
- `DomainType` 各取值语义、`DomainCnt` 与 `DomainType` 的组合约束（单域名/通配符/多域名搭配规则）未在离线摘要中给出，涉及此类场景时查询官方 schema，不得凭字段名推断。
- `Period`：官方描述含自 2020-09-01 起的证书签发政策注记，离线摘要在此截断；涉及签发有效期承诺时先核对官方资源页。
- `Service` 以 [ROS Order 定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-order) 为准。`NoNeed` 不启用产品服务，`ExpeditedProduct` 请求协助，`DeployProduct` 和 `SM2DeployProduct` 分别是普通加密和 SM2 加密部署服务。该枚举未给出与证书自动化版本的对应关系。选型约束中保留用户指定的服务版本和升级限制。未核实版本映射时，不把任何 `Service` 枚举列为用户必选或禁选，也不据此承诺部署。
- 先确认 HTTPS 在哪里终止。[证书自动化标准版](https://help.aliyun.com/zh/ssl-certificate/product-overview/billing-overview) 支持对接的云产品部署，不含 ECS 服务器部署节点。站点在 ECS 上终止 HTTPS 时，标准版可在签发后下载证书、自行安装并更新。清单中把自动化服务版本与证书类型分开列明，方案理由和拓扑标注实际安装方式。
- 专业版、旗舰版支持[服务器部署](https://help.aliyun.com/zh/ssl-certificate/server-deployment-deploy-the-ssl-certificate-to-cloud-or-on-premises-servers)。先确认目标服务器有节点授权，再创建部署任务、关联证书与域名并完成服务器接入（EAB），才能自动部署。购买订单本身不会推送证书或配置站点。
- 输出：离线摘要标注“可用输出属性”但未列出属性名，`Ref` 返回的主标识语义也未给出。`Ref` 引用已声明的 `Order` 资源在结构上合法（通用 ROS 规则，见组合示例）；但 `Order` 的返回值语义与 `Fn::GetAtt` 属性名均未经确认，依赖返回值含义或写入任何 `Fn::GetAtt` 属性名前，须经 ROS `GetResourceType` 或官方资源页确认，不得臆造属性名或语义。

来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-order

## ALIYUN::CAS::Certificate 字段约束

属性均位于资源 `Properties` 下，为平级字段。

| 属性 | 类型 | 必填 | 约束 |
| --- | --- | --- | --- |
| `Cert` | string | 是 | 证书内容，须使用 PEM 编码格式 |
| `Key` | string | 是 | 证书私钥内容，须使用 PEM 编码格式 |
| `Name` | string | 是 | 自定义证书名称，同一用户下不可重复 |
| `Lang` | string | 否 | 请求与接收消息的语言类型；可用取值未在摘要中列出，使用前查询官方 schema |
| `SourceIp` | string | 否 | 请求的源 IP 地址 |

- 输出：`CertId`（证书 ID），这是离线摘要中唯一核实的输出属性，用 `{"Fn::GetAtt": ["<证书逻辑ID>", "CertId"]}` 获取。
- `Key` 为敏感数据：由调用方经参数注入，参数设置 `NoEcho: true`，不在模板中硬编码明文私钥。

来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-certificate#concept-xsc-jmm-4fb

## 引用与命名通用规则

- 用户明确指定的资源逻辑 ID、参数名与输出名必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用本页示例名称替代。本页示例名称均为占位符，不构成命名建议；用户指定的命名及未授权改动的部分必须原样保留。
- `Ref` 的合法目标：已声明资源、已声明参数、支持的 ROS 伪参数（如 `ALIYUN::StackId`）；引用资源时返回该资源的主标识。
- `Fn::GetAtt` 只能获取已声明资源的合法输出属性，属性名必须存在于官方 schema；参数与伪参数不能作为被取属性的目标资源。两个运算符的合法目标集合不同，必须分别核对，不得合并或混用。
- 每个资源显式声明 `Properties`；属性取值优先引用参数，避免硬编码。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；本页介绍的可选能力（如 `DomainCnt`、`DomainType`、`Period`、`Service`、`Lang`、`SourceIp`）仅在用户提出相应需求时启用，并说明启用条件。
- 用户以文字指定的资源模式、版本或规格，必须显式写入对应 ROS 属性，即使等于服务默认值。
- 任务必需但未确认的字段，应查询目标官方 schema；无法确认时在交付说明中明示，不得编造。
- CAS 资源的字段约束仅适用于 CAS 资源；模板中既有的其他产品资源不得据此删除或改写。
- 所有输出变量必须定义 `Label`（见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)）；参数的 `Label` 与分组按 [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md) 执行，`AssociationProperty` 取值规则见下节。

## 条件化创建、敏感参数与 AssociationProperty

按开关参数决定是否创建资源时：

1. 声明 String 参数并设置 `AllowedValues` 枚举；
2. 在 `Conditions` 中用 `Fn::Equals` 定义条件，第一个操作数 `Ref` 该参数，第二个为对应枚举值；
3. 资源通过 `Condition` 字段挂载该条件；
4. 依赖该资源 `Fn::GetAtt` 的输出应挂载同一 `Condition`，避免条件为假时引用未创建的资源。

敏感与长文本参数：

- `Cert`、`Key` 等敏感内容由调用方经参数提供，不在模板中硬编码真实证书或私钥；私钥参数设置 `NoEcho: true` 避免回显。

参数 `AssociationProperty`（控制台候选值关联，属参数元信息而非资源属性）取值必须有来源，不得猜测：

- 共享参数规范要求所有参数添加 `AssociationProperty`，但其高频表无 CAS 条目，离线官方产品摘要也未给出 CAS 参数的任何 `AssociationProperty` 取值：长文本 PEM 参数（`Cert`、`Key`）与证书名称、枚举开关等短字符串参数均无已核实取值，不得凭字段用途或文本长度推断（如假定长文本对应某个多行输入关联值）。离线材料（本页与共享高频表）之外没有已核实的 CAS 取值，无需为此在本地知识库反复检索；确需取值时按下条处理顺序查询官方文档。
- 处理顺序：共享参数规范与技能中“所有参数必须添加 `AssociationProperty`”属通用要求，不构成任务强制要求，无已核实取值时不必为确认该元信息先行检索。任务或用户未强制要求该元信息时，保留 `Label` 与参数分组、省略 `AssociationProperty`，并在交付说明中注明该值未确认；任务强制要求时，按共享规范调用一次 `aliyun_doc_search(keywords="AssociationProperty <产品名>", category_id=28850)` 确认，仍无法确认则如实标注未确认，不得编造或反复重试。

## 最短组合示例（占位符）

在同一模板中组合证书订单与已有证书上传、实现“申请新证书 + 统一管理”的最短结构示意。所有 `<...>` 为占位符，交付时替换为用户实际指定的逻辑 ID、参数名与合法取值并逐字保留，同步更新所有引用表达式；示例仅填写必填属性，未填任何可选属性，不是完整业务答案。参数 `Label` 与分组按共享参数规范补齐；`AssociationProperty` 按上节规则仅填写已核实取值，无已核实取值且任务未强制要求时省略并注明。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "<CertBrand参数名>": { "Type": "String" },
    "<CertType参数名>": { "Type": "String" },
    "<证书PEM参数名>": { "Type": "String" },
    "<私钥PEM参数名>": { "Type": "String", "NoEcho": true },
    "<证书名称参数名>": { "Type": "String" }
  },
  "Resources": {
    "<订单逻辑ID>": {
      "Type": "ALIYUN::CAS::Order",
      "Properties": {
        "CertBrand": { "Ref": "<CertBrand参数名>" },
        "CertType": { "Ref": "<CertType参数名>" }
      }
    },
    "<证书逻辑ID>": {
      "Type": "ALIYUN::CAS::Certificate",
      "Properties": {
        "Cert": { "Ref": "<证书PEM参数名>" },
        "Key": { "Ref": "<私钥PEM参数名>" },
        "Name": { "Ref": "<证书名称参数名>" }
      }
    }
  },
  "Outputs": {
    "<订单输出名>": {
      "Label": "<订单输出标签>",
      "Value": { "Ref": "<订单逻辑ID>" }
    },
    "<证书ID输出名>": {
      "Label": "<证书ID输出标签>",
      "Value": { "Fn::GetAtt": ["<证书逻辑ID>", "CertId"] }
    }
  }
}
```

- `Order` 的必填属性也可写字面枚举值；经参数提供时，如设置 `AllowedValues`，须与资源官方枚举一致。
- `<订单输出名>` 用 `Ref` 引用已声明资源，仅为结构示意，`Order` 返回值语义未经官方确认（见其字段约束）；`<证书ID输出名>` 用 `Fn::GetAtt` 获取已声明资源的 `CertId` 属性。
- 替换占位符后须为合法 JSON，引用目标均在模板内声明，并通过离线校验。

## 必要校验与官方 schema 查询时机

查询顺序：

1. 本页与随附离线官方知识摘要；
2. `knowledge://` ROS 通用页（模板结构、参数规范）；
3. ROS `GetResourceType`（如 `aliyun_api_doc`，product=ros、action=GetResourceType、detail=full）查询目标资源 schema，或 `aliyun_doc_search` 检索官方文档；
4. 仍无法确认的字段，在交付说明中标注未确认，不得猜测。

工具瞬时失败重试：`GetResourceType` 元数据或文档检索出现“暂时不可用”、DNS 解析失败等瞬时错误时，短暂等待后对同一调用重试一次；仍失败则如实报告瞬时失败，不得据此认定 API 不受支持，也不得编造字段；改用已核实的离线官方材料与已知官方 URL 完成模板。不得把搜索失败当作产品能力缺失。

离线校验（交付前必做）：

- JSON/YAML 可解析；`Resources`、`Parameters`、`Outputs` 结构与用户要求一致；
- 资源 `Type` 正确，必填属性齐全且位于 `Properties` 下；
- 每个 `Ref` 目标为已声明资源、已声明参数或支持的伪参数；每个 `Fn::GetAtt` 目标为已声明资源且属性合法（`Certificate` 仅核实 `CertId`；`Order` 的输出未经官方确认前不得写入 `Fn::GetAtt`）；
- 枚举与范围符合本页约束（如 `CertBrand`、`CertType`、`DomainCnt` 1–500、`Period` 1–3），枚举值逐字匹配；
- 输出均含 `Label`；如使用条件，输出的 `Condition` 与所依附资源保持一致；
- 用户指定的逻辑 ID、参数名、输出名与引用表达式逐字保留。

校验边界：以上为离线语法与结构校验，不等同于 ROS 服务端校验或部署验证；校验通过仅证明模板结构合法，不证明库存、权限、部署或运行时状态。

## 官方来源

- `ALIYUN::CAS::Order`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-order
- `ALIYUN::CAS::Certificate`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-certificate#concept-xsc-jmm-4fb
- 字段类型、必填性、AllowedValues 与 Range 依据官方 GetResourceType 属性摘要（离线提供）；摘要截断或未列出的字段以官方文档页/实时 schema 为准。来源 URL 仅用于溯源，不要求联网抓取。
