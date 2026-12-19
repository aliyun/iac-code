# SSL 证书（CAS）

阿里云 SSL 证书（SSL Certificates，产品代码 cas）用于 SSL/TLS 证书的申请、签发、上传与统一管理，为 HTTPS 站点与云产品提供证书来源。ROS 常用两条独立路径：`ALIYUN::CAS::Order` 申请新证书，`ALIYUN::CAS::Certificate` 上传已有证书并纳管。本页只覆盖这两条常用路径；先在本页选定路径。单资源上传且本页已列全所需字段时，直接用本页结论完成模板与离线核对，不读专题、通用 ROS 页或官方资源页；仅多环境上传或复用、草稿/部署排查、订单细节或字段未确认时，才按下文读取对应专题。

## 资源选型与依赖

- **需要新签发证书**：使用 `ALIYUN::CAS::Order`，适用于尚无证书内容、需要向 CA 下单的场景；品牌、枚举、时长、增值服务与输出边界见[申请新证书（证书订单）](knowledge://clouds/aliyun/products/cas/certificate-order.md)，依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-order)。
- **已持有 PEM 证书内容与私钥，只需纳入统一管理**：使用 `ALIYUN::CAS::Certificate`。它是创建型资源，由栈新建纳管记录，不是只读查询；`Cert`、`Key`、`Name` 必填且均为 String，`Cert`/`Key` 须 PEM，`Lang`、`SourceIp` 可选且均为 String，五项属性均不允许更新，`Name` 同账号唯一，唯一输出为 `CertId`，依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-certificate#concept-xsc-jmm-4fb)。输入参数逐项引用调用方为对应内容提供的参数；参数命名以调用方明确指定或模板既有约定为准，`Lang`、`SourceIp` 不因 API 常用名而改写，调用方指定的参数名与引用表达式逐字保留。更换内容、私钥或名称须新建纳管记录并更新引用。
- **同账号多环境上传或复用**：先按证书材料、账号内同名占用与复用目标判定分支和名称，再设计条件、输出与下游取值；顺序与哪些判断可直接作答见[多环境前置检查与查阅路径](knowledge://clouds/aliyun/products/cas/certificate-upload.md#多环境前置检查与查阅路径)。判据：`Lang` 与 `SourceIp` 是可选且不可更新的请求元数据，分别只描述请求/接收消息语言与请求来源 IP；无调用方明确要求时可省略，它们不是访问白名单、部署范围或生效开关，详见[可选请求元数据与证书生效条件的边界](knowledge://clouds/aliyun/products/cas/certificate-upload.md#可选请求元数据与证书生效条件的边界)。
- **Certificate 配置或部署失败**：出现草稿未解析、参数误绑定、条件错位、输出缺失或运行期失败，读[证书配置与故障排查](knowledge://clouds/aliyun/products/cas/certificate-troubleshooting.md)即可定位修复；“复用现有条件”指沿用模板中已声明的 `Conditions` 条件名，不是复用已有证书，勿因此改读上传专题。单资源草稿修复不必再读上传专题、订单专题或通用 ROS 页；仅多环境分支或名称未定时先完成上一条前置判定。
- **路径独立**：`Certificate` 的 `Cert`、`Key`、`Name` 由调用方提供，官方未确认与 `Order` 存在直接属性依赖，不得臆造跨资源 `Fn::GetAtt`；同模板可并列声明，需要顺序时用 `DependsOn` 或引用关系表达。

## 关键约束与查询顺序

按决策先后执行，避免逐字段重复查询：

1. **先采用已核实结论**：本页和所选专题已核实的必填性、类型、不可更新、账号级同名约束、可选请求元数据语义与输出直接采用；所需字段全部命中时，先完成模板与离线核对，与记忆冲突时以本页结论为准，不为裁决重复调用 `GetResourceType` 或重抓同一官方页。`CertId` 是 `Certificate` 唯一 `Fn::GetAtt` 输出；`CertificateId` 相关记法的分工见[证书ID命名易混边界](knowledge://clouds/aliyun/products/cas/certificate-troubleshooting.md#证书ID命名易混边界)。
2. **选定路径后只读对应专题**：路径在本页判定后，一次只读判定对应的专题，不并行翻页，也不在读取专题的同时发起官方页查询；两条路径都涉及时才读两个专题。多环境上传或复用已有证书的分支与定名决策读[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)；草稿修复或配置/部署失败（含仅沿用既有条件名与既有绑定）读[证书配置与故障排查](knowledge://clouds/aliyun/products/cas/certificate-troubleshooting.md)，单资源场景读完该页即可作答；申请新证书读[申请新证书（证书订单）](knowledge://clouds/aliyun/products/cas/certificate-order.md)。证书内容与私钥属敏感数据，一律经调用方参数注入、不硬编码；防回显取舍见[上传并纳管已有证书“资源输入与敏感信息”](knowledge://clouds/aliyun/products/cas/certificate-upload.md#资源输入与敏感信息)。
3. **仅未确认字段做一次定向查询**：本页与专题未列或标注未确认的字段、约束或输出，优先用[Certificate 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-certificate#concept-xsc-jmm-4fb)或 ROS `GetResourceType` 核对同一资源；同一资源未确认项合并为一次查询，无法确认时如实标注，不得猜测。
4. **通用 ROS 页仅在缺口时读**：CAS 专题已覆盖条件化创建、`Fn::If`、条件输出、`DependsOn` 并列、参数绑定、命名、无默认值表达必填与 `NoEcho` 取舍；未解析资源类型、参数类型、属性绑定、条件名复用与输出修复都不构成读取理由，也不要与产品专题或官方资源页并行读取。仅需要专题未覆盖的通用规则（如嵌套栈、复杂条件函数、`Label` 或分组）时，才读[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)或[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
5. **属性取舍**：只填写必填或调用方明确要求的项；调用方以文字指定的模式、版本或规格须写入对应 ROS 属性，即使等于服务默认值。CAS 字段约束仅适用于 CAS 资源，不得据此改写其他产品资源。

## 相关导航

- [产品知识导航](knowledge://clouds/aliyun/products/index.md)
