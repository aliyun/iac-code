# SSL 证书（CAS）

阿里云 SSL 证书（SSL Certificates，产品代码 cas）用于 SSL/TLS 证书的申请、签发、上传与统一管理，为 HTTPS 站点与云产品提供证书来源。原生 ROS 中有两条相互独立的路径：`ALIYUN::CAS::Order` 向 CA 下单申请新证书，`ALIYUN::CAS::Certificate` 把已有证书的 PEM 内容与私钥上传纳管。CAS 还有其他资源类型，以官方 ROS 资源目录为准，本页场景不构成产品全局限制；未列出或标注未确认的字段，使用前经 ROS `GetResourceType` 或官方资源页核实，不得臆造。

## 核心选型：申请新证书还是上传已有证书

- **需要新签发证书**：用 `ALIYUN::CAS::Order`，按品牌（`CertBrand`）与证书类型（`CertType`）下单，由 CA 签发，域名数量、服务时长与增值服务按需配置。取值判断与输出未确认边界见[申请新证书（证书订单）](knowledge://clouds/aliyun/products/cas/certificate-order.md)，依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-order)。
- **已持有证书内容与私钥（PEM），只需纳入统一管理**：用 `ALIYUN::CAS::Certificate`（创建型资源，由栈新建纳管记录，不是只读查询），必填 `Cert`、`Key`、`Name`（官方定义均不允许更新，更换证书内容须新建纳管记录，不能原地更新原资源），唯一已核实输出 `CertId`，不发起新签发。按环境开关部分环境上传、其余环境复用已纳管证书时，复用分支的证书 ID 由参数传入既有值，输出与下游用同一条件的 `Fn::If` 在参数值与新建资源 `CertId` 之间取值。输入依赖、命名复用、敏感参数、条件化创建与复用取值的决策和排查顺序见[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)，依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-certificate#concept-xsc-jmm-4fb)。
- **两条路径独立**：`Certificate` 的 `Cert`、`Key`、`Name` 均由调用方提供，不来自 `Order` 的返回值；官方未确认两者间直接属性依赖，不得臆造跨资源 `Fn::GetAtt`（如让 `Certificate` 引用 `Order` 的输出）。可在同一模板并列声明完成“证书申请 + 统一管理”，无依赖时并行创建，需要执行顺序时用 `DependsOn` 或引用关系表达。

## 关键约束

- 每个资源显式声明 `Properties`，取值优先引用参数、避免硬编码；只填写用户要求、必填或条件必填的属性，可选能力（`Lang`、`SourceIp`、`DomainCnt`、`DomainType`、`Period`、`Service`）仅在需求明确时启用，不主动补齐默认值。用户以文字指定的资源模式、版本或规格必须显式写入对应 ROS 属性，即使等于服务默认值。
- 证书内容与私钥属敏感数据，一律经调用方参数注入并防回显，不在模板中硬编码（处理细节见上传专题）。
- 枚举与范围逐字核对（含大小写与空格，如 `Digicert pro`）；官方摘要截断或未列出的语义先查 schema，无法确认时在交付说明中如实标注，不得猜测。
- CAS 字段约束仅适用于 CAS 资源，不得据此删除或改写模板中其他产品的既有资源。
- 按环境开关条件化创建与复用取值、条件与输出的一致性、上传失败与条件引用不一致的排查顺序、`Ref` 与 `Fn::GetAtt` 的合法目标、参数 `AssociationProperty` 取舍等具体判断见[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)；订单品牌、类型、规模、时长与配套服务的取值判断见[申请新证书（证书订单）](knowledge://clouds/aliyun/products/cas/certificate-order.md)。

## 查询顺序与失败重试

1. 本页与上述专题（含随附离线官方属性摘要）。摘要已确认的必填属性、属性类型与已核实输出直接采用，不再为“保险”用 `GetResourceType` 复核同一批字段。其中 `ALIYUN::CAS::Certificate` 的属性表与返回值已在离线官方摘录中完整给出（见上传专题），任务要求“按资源定义补齐全部必填属性”时据此直接补齐即可，无需再调用 `GetResourceType` 或抓取官方页面复核该资源。只有摘要未覆盖、被截断，或需要写定字面取值、核对可用枚举时才进入第 3 步。
2. 共享 ROS 规范页：[模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)（结构、条件部署、`DependsOn`、输出 `Label`）、[参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)（`AssociationProperty`、`NoEcho`、`Label`、分组）。
3. 仍未确认的字段：用 ROS `GetResourceType`（如 `aliyun_api_doc`，product=ros、action=GetResourceType、detail=full）查询目标资源 schema，或 `aliyun_doc_search` 检索官方文档。
4. 仍无法确认时，在交付说明中如实标注未确认，不得猜测字段或语义。

查询遇到“暂时不可用”、DNS 解析失败等瞬时错误时，短暂等待后对同一调用重试一次；仍失败则如实报告瞬时失败，改用已核实的离线官方材料与已知官方 URL 完成模板。不得把检索失败当作 API 不受支持或产品能力缺失，也不得据此编造字段。

## 交付前离线校验

通用结构、条件部署与输出 `Label` 规则见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。CAS 模板额外核对：

- 必填属性齐全且位于 `Properties` 下；枚举与范围逐字符合对应专题约束。
- `Fn::GetAtt` 仅使用已核实属性：`Certificate` 仅 `CertId`；`Order` 未经官方确认前不得写入任何属性名。
- 条件化创建时，输出与下游不得无条件引用被跳过资源；复用分支仍需证书 ID 时，按上传专题核对条件、既有 ID 参数、输出与下游引用四处一致（仅上传分支需要输出时才给输出挂同一 `Condition`）。
- 任务明确限定可用字段集合时，参数与输出只保留被要求的键，不额外添加 `Label`、`Description` 等元信息键；未限定时按共享规范补齐（见上传专题）。

以上为离线语法与结构校验，不等同于 ROS 服务端校验或部署验证，不证明证书库存、账号权限、实际部署或运行时状态。

## 相关导航

- [产品知识导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)
