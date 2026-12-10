# 申请新证书（ALIYUN::CAS::Order）

产品入口：[SSL 证书（CAS）](knowledge://clouds/aliyun/products/cas/cas.md)。本专题覆盖向 CA 下单申请/购买新证书的订单资源；已持有 PEM 证书与私钥、只需统一管理时，改用[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)，不必下单。

## 何时采用与会影响选择的条件

尚无可上传的证书内容、需要新签发证书时采用本资源。属性均位于资源 `Properties` 下，为平级字段，无嵌套配置对象或列表项；不得凭 API/SDK 参数名推断 ROS 层级。约束依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-order)，摘要截断处以官方 schema 为准。

必填 `CertBrand` 与 `CertType` 决定下单的 CA 品牌与证书类型。已核实取值如下，完整枚举以官方资源页为准：

- `CertBrand`：`Rapid`、`Globalsign`、`vTrus`、`Wosign`、`Digicert`、`Digicert pro`、`Geotrust`、`CFCA`。注意 `Digicert pro` 含空格且大小写敏感。
- `CertType`：`DV`、`OV`、`EV`，按业务验证等级选择。

这些值可写字面枚举值，也可经参数提供；参数声明 `AllowedValues` 时，须与官方资源定义核对一致。最短局部示意（占位符，非完整模板）：

```json
"Properties": {
  "CertBrand": { "Ref": "<品牌参数名>" },
  "CertType": { "Ref": "<证书类型参数名>" }
}
```

以下可选属性仅在业务需要对应能力时填写，不为“完整性”主动补齐默认值：

- `DomainCnt`：证书包含的域名数量，整数范围 1–500。
- `DomainType`：已核实取值为 `one`、`all`、`multiple`；各取值语义、与 `DomainCnt` 及单域名/通配符/多域名搭配的组合规则未在已核实材料中给出，涉及此类场景先查官方 schema。
- `Period`：证书服务时长，单位年，范围 1–3。官方描述含自 2020-09-01 起的证书签发政策注记且摘要在此截断，涉及签发有效期承诺时先核对官方资源页。
- `Service`：已核实取值为 `VipProduct`、`NoNeed`、`ExpeditedProduct`、`DeployProduct`、`SM2DeployProduct`。已核实语义仅 `NoNeed`＝不申请任何服务、`ExpeditedProduct`＝请求协助服务；其余枚举说明被截断，启用前查询官方 schema。

按环境跳过下单时，用资源级 `Condition` 控制整个 `ALIYUN::CAS::Order`；`CertBrand` 与 `CertType` 是必填属性，不能用省略它们的方式表达“跳过订单”。

## 资源依赖与输出

- 本资源与 `ALIYUN::CAS::Certificate` 是独立路径；官方定义未给出二者直接属性依赖。可以在同一模板并列声明完成“申请 + 纳管”的业务组合，但上传资源的输入仍由调用方提供。
- 已核实材料标注本资源“可用输出属性”但未列出属性名，`Ref` 返回的主标识语义也未给出。`Ref` 引用已声明资源在通用 ROS 结构上合法，但返回值含义没有可引用的产品级结论；下游依赖其含义或写入 `Fn::GetAtt` 前，必须经 ROS `GetResourceType` 或官方资源页确认，不得臆造属性名或语义。
- 需要固定创建顺序时使用 `DependsOn`；如改用引用关系建立依赖，先确认引用目标、返回值语义和输出属性，再写入模板。
- 参数 `AssociationProperty` 的取舍与查询规则见[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)的“敏感信息与参数元数据”一节，同样适用于本资源的参数。

## 使用前核对与易错边界

- `Type` 为 `ALIYUN::CAS::Order`；`CertBrand`、`CertType` 必填且平级位于 `Properties` 下，不是 API/SDK 参数的嵌套对象。
- 枚举与范围逐字、逐值核对，不因大小写、空格或全半角差异自行改写；`DomainCnt` 为 1–500，`Period` 为 1–3 年。
- `Order` 输出属性未经官方确认前，不写入任何 `Fn::GetAtt`，也不把“`Ref` 结构合法”当作“返回值语义已确认”；条件化创建时，依赖本资源输出的输出项与资源挂载同一 `Condition`。
- 不把 `Order` 返回值当作 `Certificate` 的 `Cert`、`Key` 或 `Name` 来源；两者并列时仍分别按各自输入约束配置。
- 本资源字段约束仅适用于 `ALIYUN::CAS::Order`，不据此改写其他 CAS 资源或其他产品的既有配置。
- 以上是结构与取值核对，不等同于 ROS 服务端校验或部署验证，不证明证书库存、账号权限、实际部署或运行时状态。

未确认字段、官方 schema 查询顺序、瞬时失败重试和离线回退见[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)的“官方 schema 查询与离线回退”（CAS 通用）。
