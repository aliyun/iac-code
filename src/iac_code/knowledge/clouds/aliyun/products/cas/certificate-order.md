# 申请新证书（ALIYUN::CAS::Order）

产品入口：[SSL 证书（CAS）](knowledge://clouds/aliyun/products/cas/cas.md)。本专题覆盖向 CA 下单申请/购买新证书的订单资源；已持有 PEM 证书与私钥、只需统一管理时改用[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)，不必下单；需要由栈创建 SSL 证书并选择 CSR 来源时见[创建 SSL 证书](knowledge://clouds/aliyun/products/cas/ssl-certificate-create.md)。路径独立（含 `DependsOn` 创建顺序与跨资源引用限制）、条件挂载与敏感参数规则见入口。

## 何时采用与会影响选择的条件

尚无可上传的证书内容、需要按订单规格与服务时长向 CA 下单申请/购买新证书时采用本资源。若调用方要求由栈创建证书资源、提交申请信息（绑定域名、联系人、CSR、域名验证方式），改用[创建 SSL 证书](knowledge://clouds/aliyun/products/cas/ssl-certificate-create.md)；两者输入字段与输出属性名各自独立，不互相套用。约束依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-order)。

必填 `CertBrand` 与 `CertType` 决定下单的 CA 品牌与证书类型，已核实取值如下（完整枚举以官方资源页为准）：

- `CertBrand`：`Rapid`、`Globalsign`、`vTrus`、`Wosign`、`Digicert`、`Digicert pro`、`Geotrust`、`CFCA`；`Digicert pro` 含空格且大小写敏感。
- `CertType`：`DV`、`OV`、`EV`，按业务验证等级选择。

取值可写字面量，也可经参数提供；参数声明 `AllowedValues` 时须与官方资源定义核对一致。

以下可选属性仅在业务需要对应能力时填写：

- `DomainCnt`：证书包含的域名数量，整数范围 1–500。
- `DomainType`：已核实取值 `one`、`all`、`multiple`；各取值语义及与 `DomainCnt`、单域名/通配符/多域名搭配的组合规则未在已核实材料中给出。
- `Period`：证书服务时长，单位年，范围 1–3。官方描述含自 2020-09-01 起的证书签发政策注记且摘要在此截断。
- `Service`：已核实取值 `VipProduct`、`NoNeed`、`ExpeditedProduct`、`DeployProduct`、`SM2DeployProduct`；已核实语义仅 `NoNeed`＝不申请任何服务、`ExpeditedProduct`＝请求协助服务，其余枚举说明被截断。

## 资源依赖与输出

- 已核实材料标注本资源“可用输出属性”但未列出属性名，`Ref` 返回的主标识语义也未给出。`Ref` 引用已声明资源在通用 ROS 结构上合法，但返回值含义没有可引用的产品级结论；下游依赖其含义或写入 `Fn::GetAtt` 前，必须经 ROS `GetResourceType` 或官方资源页确认，不得臆造属性名或语义，也不把“`Ref` 结构合法”当作“返回值语义已确认”。
- 参数 `AssociationProperty` 的取舍与查询规则见[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)的“参数字段与元数据取舍”，同样适用于本资源的参数。

## 易错边界

- 本资源字段约束仅适用于 `ALIYUN::CAS::Order`，不外推到其他资源。
- 离线结构与取值核对不证明证书库存、账号权限、实际部署或运行时状态。

未确认字段的查询顺序、瞬时失败重试与离线回退见[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)的“官方 schema 查询与离线回退”（CAS 通用）。
