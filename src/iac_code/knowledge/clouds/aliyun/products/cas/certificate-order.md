# 申请新证书（ALIYUN::CAS::Order）

产品入口：[SSL 证书（CAS）](knowledge://clouds/aliyun/products/cas/cas.md)。本专题覆盖按品牌与证书类型向 CA 下单申请/购买新证书的订单资源，适用于还没有证书内容、需要新签发的场景；已持有 PEM 证书与私钥只需纳管时改用[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)，不必下单。各路径可在同一模板并列声明，组合完成“证书申请 + 统一管理”；按域名列表直接创建新证书（最多 5 个域名）另见[创建 SSL 证书的配置与排查](knowledge://clouds/aliyun/products/cas/certificate-creation.md)。

## 品牌与证书类型

属性均位于资源 `Properties` 下，为平级字段，无嵌套配置对象或列表项，不得凭字段名或 API/SDK 参数推断 ROS 层级。约束依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-order)，离线摘要截断处须以官方 schema 为准。

必填 `CertBrand` 与 `CertType` 决定下单的 CA 品牌与证书类型，取值须逐字匹配官方 AllowedValues（含大小写与空格，如 `Digicert pro`），AllowedValues 之外的写法无效：

- `CertBrand` 已核实取值：`Rapid`、`Globalsign`、`vTrus`、`Wosign`、`Digicert`、`Digicert pro`、`Geotrust`、`CFCA`；完整枚举以官方资源页为准。
- `CertType` 区分 `DV`、`OV`、`EV` 三类验证等级，按业务合规要求选择。

两者可写字面枚举值，也可经参数提供；经参数提供且设置 `AllowedValues` 时，须与资源官方枚举一致。

## 规模、时长与配套服务

以下可选属性仅在用户提出相应需求时启用并说明启用条件，不主动补齐默认值。

- `DomainCnt`：证书包含的域名数量，范围 1–500，仅适用 `Order` 订单路径；不得套用到 `ALIYUN::CAS::SslCertificate` 创建路径（`Domains` 最多 5 个域名，见[创建 SSL 证书的配置与排查](knowledge://clouds/aliyun/products/cas/certificate-creation.md)）。
- `DomainType`：已核实枚举为 `one`、`all`、`multiple`；各取值语义及与 `DomainCnt` 的组合约束（单域名/通配符/多域名搭配规则）未在离线摘要中给出，涉及此类场景先查官方 schema，不得凭字段名推断。
- `Period`：证书服务时长，单位年，范围 1–3。官方描述含自 2020-09-01 起的证书签发政策注记且离线摘要在此截断，涉及签发有效期承诺时先核对官方资源页。
- `Service`：是否开通其他服务，已核实枚举为 `VipProduct`、`NoNeed`、`ExpeditedProduct`、`DeployProduct`、`SM2DeployProduct`。已核实语义仅 `NoNeed`＝不申请任何服务、`ExpeditedProduct`＝请求协助服务；其余枚举说明在离线材料中被截断，不得凭枚举名推断含义，启用前查询官方 schema。

## 输出未确认与资源依赖

- 离线摘要标注“可用输出属性”但未列出属性名，`Ref` 返回的主标识语义也未给出。`Ref` 引用已声明的 `Order` 资源在结构上合法（通用 ROS 规则），但依赖返回值含义或写入任何 `Fn::GetAtt` 属性名前，须经 ROS `GetResourceType` 或官方资源页确认，不得臆造属性名或语义。
- `Order` 与 `ALIYUN::CAS::Certificate` 是独立路径：`Certificate` 的必填输入来自调用方，官方定义未确认两者间直接属性依赖，不得让 `Certificate` 引用 `Order` 的输出。如需把签发结果传给下游资源，先经官方 schema 确认其输出属性名再引用。

## 易错边界与未确认字段

- 枚举拼写偏差（如 `Digicert pro` 的空格与大小写）会直接导致取值无效；把未确认的输出属性名写入 `Fn::GetAtt`，或把“`Ref` 结构合法”误当“返回值语义已确认”，都无官方依据。
- 本页未列出或摘要截断的字段，按产品入口的[关键约束与查询顺序](knowledge://clouds/aliyun/products/cas/cas.md)处理，仍无法确认时在交付说明中如实标注。
- 参数 `AssociationProperty` 的取舍与查询规则见[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)的“输出、引用与参数元信息”一节，同样适用于本资源的参数。
