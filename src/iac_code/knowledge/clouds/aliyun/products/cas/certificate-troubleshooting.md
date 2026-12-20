# 证书配置与故障排查（ALIYUN::CAS::Certificate）

产品入口：[SSL 证书（CAS）](knowledge://clouds/aliyun/products/cas/cas.md)。本页处理已选上传路径后的配置草稿与运行期故障。先区分两类“复用”：复用已有证书是多环境分支决策，前置检查与完整条件化设计见[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)；复用已声明的 `Conditions` 条件名或既有绑定表达式属草稿修复，本页可直接作答。需求已明确为单资源上传、草稿修复或“复用现有条件”时，直接按本页排查，不必先读上传专题、订单专题或通用 ROS 页。`SslCertificate` 新建路径的草稿与条件化创建排查见[创建 SSL 证书的配置与排查](knowledge://clouds/aliyun/products/cas/certificate-creation.md)。

## 排查顺序

1. 涉及多环境上传、复用已有证书、分支或名称未定时，先按上传专题的[多环境前置检查与查阅路径](knowledge://clouds/aliyun/products/cas/certificate-upload.md#多环境前置检查与查阅路径)确定分支与名称；需求已明确为单资源上传、分支已定，或仅要求沿用既有条件名与既有绑定时，直接进入第 2 步。
2. 再离线核对资源 `Type`、参数 `Type`、属性绑定与命名，确保没有误用其他资源输入。
3. 再核对资源 `Condition`、输出与下游引用是否使用同一条件，且输出经 `Fn::GetAtt` 取 `CertId`。
4. 最后按失败分支定位：复用分支优先查条件引用，上传分支依次查绑定、PEM、私钥匹配与同账号重名。
5. 仅本页未列字段，才合并为一次[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-certificate#concept-xsc-jmm-4fb)或 ROS `GetResourceType` 查询；账号库存、权限与部署结果不在本页推断。类型、绑定、命名、条件与输出修复不需要通用 ROS 页；仅嵌套栈、复杂条件函数、`Label` 或分组等本页未覆盖规则才按产品入口[关键约束与查询顺序](knowledge://clouds/aliyun/products/cas/cas.md#关键约束与查询顺序)的通用页判据读取。

## 模板草稿未解析与误绑定的排查

草稿存在未解析占位项、属性误绑定或启用条件错位时，先按以下顺序离线定位；这些判断本页与产品入口可直接作答，不需要 `GetResourceType` 或账号查询：

1. **资源 `Type` 未解析**：已持有 PEM 材料要纳管用 `ALIYUN::CAS::Certificate`；尚无证书内容需要下单新签发改用 `ALIYUN::CAS::Order`，按域名列表直接创建新证书用 `ALIYUN::CAS::SslCertificate`（其草稿与配置排查读[创建 SSL 证书的配置与排查](knowledge://clouds/aliyun/products/cas/certificate-creation.md)，不在本页处理）。本资源是创建型资源，不能用只读查询型资源替代。
2. **参数 `Type` 未解析**：与所引属性的类型一致；本资源五项属性均为 String，对应输入参数直接用 `String`，不为参数类型另查 schema。
3. **业务属性误绑定**：先列属性、参数名、类型、实际参数键与下游引用的映射，逐个资源核对调用方的明确绑定、其余参数命名规则和下游引用，检查是否误用另一资源输入（常见是把开关参数当业务内容）；调用方给出明确绑定时直接按其表达式恢复。CAS 资源本身不规定模板参数名；未给出明确绑定时，按模板既有命名约定与调用方参数清单核对，`Lang`、`SourceIp` 不因 API 常用名或大小写变体而改写。仍需通用参数命名规则时读[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)；敏感信息防回显见[上传并纳管已有证书“资源输入与敏感信息”](knowledge://clouds/aliyun/products/cas/certificate-upload.md#资源输入与敏感信息)；`Lang`、`SourceIp` 语义与生效边界见[上传并纳管已有证书“可选请求元数据与证书生效条件的边界”](knowledge://clouds/aliyun/products/cas/certificate-upload.md#可选请求元数据与证书生效条件的边界)，仅在确需时再读，不为命名修复另查。
4. **启用条件错位**：先看开关取值与 `Conditions` 的对应关系，把资源、输出与下游引用对齐到目标启用条件；调用方要求“复用现有条件”时直接使用已声明的条件名（例如把资源 `Condition` 从相反条件改为目标条件），不新建等价条件，也不因此读上传专题。输出值经 `Fn::GetAtt` 取 `CertId`，这是本资源唯一输出。
5. 以上仍无法判定，或涉及本页未列字段时，才按“排查顺序”第 5 步做一次定向查询。

## 上传失败与条件引用不一致的排查顺序

1. **定分支**：看开关实际取值，对照 `Conditions` 确认哪个条件为真、上传资源本次是否应当创建。
2. **复用（跳过上传）分支失败**：优先查条件引用不一致——输出或下游是否仍无条件引用被跳过资源、输出是否只挂 `Condition` 导致无 ID、既有 ID 参数是否传值。此类错误在模板解析/编排阶段，与证书内容、名称无关，不要先改名或重传 PEM。
3. **上传（创建）分支失败**：先核对 `Ref` 绑定与参数类型，确认 `Cert`/`Key`/`Name` 各自引用对应内容参数且未误用开关或其他资源参数；`Lang`、`SourceIp` 只作为请求元数据核对，不是访问控制、部署范围或生效开关，不要据此调整条件或为改变生效范围重试，边界见[可选请求元数据与证书生效条件的边界](knowledge://clouds/aliyun/products/cas/certificate-upload.md#可选请求元数据与证书生效条件的边界)；再核对 PEM 编码、私钥匹配与截断/转义；最后核对同账号重名。冲突时切到复用分支传入既有 `CertId`，或经用户允许后改名；未改变分支或名称前，不重复同一创建操作。创建型与只读查询型资源的返回属性分别按官方 schema 核对。
4. **叠加问题分别修复**：条件引用错误可能让复用分支失败，名称重复只影响上传分支；先离线复核四处一致，再分别部署验证。

## 证书ID命名易混边界

与 `CertId` 并存的 `CertificateId` 记法按下列分工对号入座，不要据此改写本资源输出，也不为命名差异反复检索：

- `CertId`：本资源唯一 `Fn::GetAtt` 输出，读取或输出证书 ID 一律用它，依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-certificate#concept-xsc-jmm-4fb)。
- `ALIYUN::CAS::SslCertificate` 的 `CertificateId`、`OrderId`：该创建型资源自身的已核实 `Fn::GetAtt` 输出，依据其[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-sslcertificate)，创建路径排查见[创建 SSL 证书的配置与排查](knowledge://clouds/aliyun/products/cas/certificate-creation.md)；不是本资源（`Certificate`）的输出，与 `CertId` 不通用，不得互相改写。
- `ALIYUN::CAS::Certificate::CertificateId`：参数 `AssociationProperty` 取值，官方说明为“SLB实例的证书”，用于选择当前地域既有证书；它不是本资源输出属性，依据[AssociationProperty 参数说明](https://help.aliyun.com/zh/ros/cas-resources)。
- 下游监听类资源（如 `ALIYUN::ALB::Listener`）的 `Certificates[].CertificateId`：下游资源自有 String 字段，官方描述为“证书ID”，依据[ALB Listener 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-listener)。

输出属性名只以本资源官方定义为准，不从下游字段名或 `AssociationProperty` 记法反推；跨资源传递的是证书 ID 取值而非属性名，多种记法并存不构成重新查询理由。
