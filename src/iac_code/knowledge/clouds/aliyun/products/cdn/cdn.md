# 内容分发网络 CDN

阿里云内容分发网络 CDN（Content Delivery Network）是由遍布全球的边缘节点服务器群组成的分布式网络：源站资源被缓存到各地加速节点，终端用户就近获取已缓存内容、无需每次回源，从而提高访问速度并分担源站压力（[什么是阿里云CDN](https://help.aliyun.com/zh/cdn/product-overview/what-is-alibaba-cloud-cdn)、[CDN 产品文档](https://help.aliyun.com/zh/cdn/)）。

在 ROS 原生模板中，CDN 的核心对象是加速域名：`ALIYUN::CDN::Domain` 创建并管理加速域名；`DATASOURCE::CDN::Domain` 按域名只读查询已有加速域名的配置。

相关导航：[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)、[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)、[产品导航](knowledge://clouds/aliyun/products/index.md)。

## 核心选型：新建还是复用加速域名

- 域名尚未接入 CDN，或要由栈统一管理域名配置 → 用 `ALIYUN::CDN::Domain` 新建，必填 `CdnType`（业务类型）与 `DomainName`；业务类型、加速区域、回源等配置判断见[创建加速域名](knowledge://clouds/aliyun/products/cdn/cdn-domain-create.md)。
- 域名已在栈外存在，只需读取其 CNAME、资源组、证书等配置或对外输出 → 用 `DATASOURCE::CDN::Domain`，必填 `DomainName` 且必须指向已存在的加速域名；数据源只读，不创建也不修改域名。接法与输出取舍见[查询与复用加速域名](knowledge://clouds/aliyun/products/cdn/cdn-domain-query.md)。
- 同栈先创建再回读（需要域名资源返回值之外的属性，如 `ResourceGroupId`）→ 数据源的 `DomainName` 用 `Fn::GetAtt` 引用域名资源的 `DomainName` 返回属性，形成隐式依赖，保证先创建后查询，无需额外 `DependsOn`；写法见查询专题。
- 只在部分环境启用查询与输出 → 把数据源和引用它的输出挂同一条件，条件不满足时既不查询也不输出。

## 关键约束

- 两类对象的 `Fn::GetAtt` 返回集合不同：`Arn` 只能向域名资源取；`ResourceGroupId`、`CdnType`、`Scope` 等只能向数据源取。向域名资源取 `ResourceGroupId` 是最常见错误，完整对照见查询专题。
- 加速区域默认仅中国内地（`domestic`）；面向海外用户必须显式改选，不能沿用默认，取值与核实要求见创建专题。
- 回源有 `Sources` 与 `OriginServers` 两个入口，同时配置时 `OriginServers` 优先，二者类型不同、结构不能互换，见创建专题。
- `RefreshOptions` 只属于数据源，控制栈更新时是否刷新查询结果，不是域名资源的属性。
- 未要求时不主动补齐可选默认值；用户明确指定的取值即使等于服务默认值，也显式写入对应属性。

## 字段核实与临时错误处理

已核实资料未展开的字段（如 `Scope` 完整枚举、回源内部格式、`CertificateConfig` 嵌套结构），按下述顺序核实，不得凭字段名或 API/SDK 参数推断 ROS 属性层级：

1. 优先使用本页与专题已核实的结论。
2. 完整 schema 与嵌套结构查 ROS `GetResourceType`：`aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<类型>"})`；仅有 API 元数据工具的环境改用 `aliyun_api_doc` 查询。
3. 业务说明与操作文档用 `aliyun_doc_search`（ROS 传 `category_id=28850`）或官方资源文档：[ALIYUN::CDN::Domain](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cdn-domain#concept-y23-vk3-fhb)、[DATASOURCE::CDN::Domain](https://help.aliyun.com/zh/ros/developer-reference/datasource-cdn-domain)。
4. “元数据暂时不可用”或 DNS 解析失败（Temporary failure in name resolution）属临时错误：短暂等待后原样重试同一调用一次；仍失败则回退已核实资料并如实说明哪些字段未核实。不得反复重试，不得据此判定 API 或产品不受支持，也不得填入未经核实的取值。

## 交付校验

交付前至少核对：资源类型拼写为 `ALIYUN::CDN::Domain`、`DATASOURCE::CDN::Domain`；必填属性齐全（资源 `CdnType`、`DomainName`，数据源 `DomainName`）；写入的 `CdnType`、`Scope`、`RefreshOptions` 取值属于已核实枚举；`Fn::GetAtt` 的属性属于对应对象的返回属性列表。写入后回读并做 JSON 解析；执行工具可用时用 `aliyun_api(product="ros", action="ValidateTemplate", params={"TemplateURL": <模板文件路径>})` 校验（TemplateURL 支持工作目录内本地文件路径），失败则分析错误、查 schema、修复后重试。通用模板语法、逻辑 ID 与参数规则见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

本页与专题仅支撑模板生成与离线校验；数据源实际查询结果与加速效果依赖部署后的云端状态，不代表库存、权限、部署或运行时健康已验证。
