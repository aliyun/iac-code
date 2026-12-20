# WAF 3.0 防护模块与容量扩展

返回 [Web应用防火墙（WAF）产品入口](knowledge://clouds/aliyun/products/waf/waf.md)。

本页适用于为 `ALIYUN::WAF3::Instance` 选择防护模块、容量扩展与日志配置。本页涉及的防护模块、容量与日志属性均为可选，仅在业务明确要求或条件必填时写入，不要因属性存在而默认开启；`Region` 是实例必填属性，其地域后果见专节。属性依据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf3-instance)。计费与版本选择见[WAF 3.0 实例购买与计费选择](knowledge://clouds/aliyun/products/waf/waf-instance-purchase.md)。

## 防护模块（boolean）与依赖关系

- `BotWebProtection`：Web 应用防护的 Bot 管理模块；`BotAppProtection`：App 防护的 Bot 管理模块。按被防护业务形态（网页业务或 App）选择。
- `FraudDetection`：风险识别（欺诈检测），**仅在启用 Bot 管理模块后才可开启**，单独打开是无效组合。官方描述：登录/注册场景使用异常手机号时匹配异常标签，对异常手机号请求拦截或要求验证码验证，按标签命中次数计费。
- `ApiSecurity`（Boolean 开关，不是对象/列表）：API 安全，检测符合指定特征的请求/响应内容以判断 API 是否存在数据泄露风险；有 API 资产或数据泄露顾虑时评估开启，上游专用输入按 Boolean 类型接入。开启的授权后果与数据处理地域约束见下节「API 安全的授权与数据处理地域」。
- `IntelligentLoadBalancing`：WAF 实例智能负载均衡。
- 实例属性只负责开通模块；防护对象接入与规则/模板在 WAF 侧配置，不在本资源属性内。

## API 安全的授权与数据处理地域（ApiSecurity × Region）

业务对请求/响应内容分析授权或数据处理地域有要求时，在 `ALIYUN::WAF3::Instance` 模板里把 `ApiSecurity` 与 `Region` 一起判断，两者都不是纯功能选项。以下依据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf3-instance)中 `ApiSecurity` 的正文描述。

- 授权后果：`ApiSecurity` 取 `true` 开启 API 安全，WAF 会检测符合指定特征的请求/响应内容，以判断 API 是否存在数据泄露风险；**开启即意味着授权 WAF 进行该内容分析**，不只是打开一个检测开关。对请求/响应内容分析有授权或合规要求的业务，先确认接受该授权再开启。
- 中国内地条件：官方同段说明，地域选择中国内地（`Region` 为 `ChineseMainland`）时，**服务部署与数据处理均在中国内地**。有数据不出境等驻留要求时，该条件本身就是选型依据。
- 非中国内地边界（未核实）：官方正文只给出中国内地条件，未说明 `OutsideChineseMainland` 的服务部署与数据处理位置，也未给出对应合规结论；**不得据此推断其处理位置或合规性**。确需该结论时查官方资源文档、WAF 官方数据处理与合规说明或官方支持，确认前标为未核实。
- 组合判断：`Region` 不能只按源站位置分组理解。源站位置分组规则见[WAF 3.0 实例购买与计费选择](knowledge://clouds/aliyun/products/waf/waf-instance-purchase.md)「地域分组」；源站位置与数据驻留要求指向不同取值时，先确认合规要求与官方地域说明再定 `Region`，不要假定满足其一即满足其二。上述地域条件出自 `ApiSecurity` 描述，不要推广为其他防护模块或全部地域的数据处理承诺。
- 关联影响：`ApiSecurity`、`Region` 在官方属性表中均标注不允许更新，开启授权或更换数据处理地域不能假定为栈内原地调整（见[WAF 3.0 实例模板属性与输出核对](knowledge://clouds/aliyun/products/waf/waf-instance-template.md)）；开启 API 安全的包年包月实例暂不支持控制台自助退订（见购买专题「退订与关闭边界」）。

## 容量扩展（integer）

取值范围来自官方 schema。短期突发流量引发沙箱时，先按[WAF 3.0 实例沙箱与流量高峰排查](knowledge://clouds/aliyun/products/waf/waf-instance-sandbox.md)区分原因，再选择扩展项：

- 扩展业务 QPS：`QpsExtension` 范围 0–30000，用于业务 QPS 超出版本内含规格；包年包月超出已购规格（版本内 QPS 与扩展 QPS 之和）的用量产生弹性后付费账单，见购买专题的计费调整说明。`ElasticQps` 范围 0–60000，是弹性 QPS（按量付费）能力，适合短期或突发流量（如活动峰值）；计费语义以官方文档与计费调整公告为准。
- 扩展防护节点：`AdditionalProtectionNodes` 范围 0–500，是多云/混合云防护扩展节点，适用于多云、本地 IDC、内网等业务无法 CNAME 接入公共云 WAF、需要本地防护的场景。反向代理模式单节点最大防护 HTTP 5,000 QPS 或 HTTPS 3,000 QPS；SDK 服务化模式单节点最大 HTTP/HTTPS 15,000 QPS，可叠加节点扩容。
- 扩展域名与独享 IP：`DomainsExtension` 范围 0–5000，用于实际接入域名数超出版本内含免费域名额度；域名计数不区分类型，主域名、子域名、泛域名各计作一个域名。`ExclusiveIPAddress` 范围 0–100，用于需要独享 IP 隔离防护时按数量扩展。

## 日志配置

- `LogService`（boolean）：是否启用 WAF 实例日志服务。
- `LogStorage`（integer）：日志存储容量，范围 3–150，单位 TB（官方资源文档）。与布尔开关 `LogService` 是两个不同属性；旧版 `ALIYUN::WAF::Instance` 的同名 `LogStorage` 是必填 string，含义与取值体系不同，不得跨版本套用，见[旧版 WAF 实例模板维护](knowledge://clouds/aliyun/products/waf/waf-legacy-instance.md)。
- `LogService` 与 `LogStorage` 属于实例资源，不等于已为某个域名开启日志采集，也不等于满足日志保留时长。按域名开启应使用 `ALIYUN::WAF::LogServiceEnable`，其前置依赖、输入与输出约束见[按域名开启 WAF 日志采集](knowledge://clouds/aliyun/products/waf/waf-domain-logging.md)。旧版 `ALIYUN::WAF::Instance` 的 `LogTime` 仅 `180`/`360` 天且不允许更新，跨代保留决策见[旧版 WAF 日志保留时长迁移核对](knowledge://clouds/aliyun/products/waf/waf-legacy-log-retention-migration.md)。

## 易错边界

- 未启用 Bot 管理就开启 `FraudDetection`，不满足官方依赖条件；离线校验时应检查该组合。
- 只把 `Region` 当源站位置分组，忽略开启 `ApiSecurity` 的内容分析授权与中国内地服务部署/数据处理条件；或据中国内地条款推断非中国内地的处理位置/合规结论（官方未说明，属未核实）。判断见本页「API 安全的授权与数据处理地域」。
- 布尔模块开关与数值容量是不同属性：不能用容量数值代替开关，也不能只开开关就假定容量已扩展。
- 把 schema 的取值范围当作免费额度：范围外的取值会被校验拒绝，范围内的用量按计费规则结算；版本内含额度先查[版本功能对比](https://help.aliyun.com/zh/waf/web-application-firewall-3-0/editions)。
- 把 `LogService` 与 `LogStorage` 混为一谈，或把旧版 string 型 `LogStorage` 的取值写进 WAF3。
- 各属性的更新行为见[WAF 3.0 实例模板属性与输出核对](knowledge://clouds/aliyun/products/waf/waf-instance-template.md)（官方正文已列属性均标注不允许更新，未列属性查官方完整属性表）；其余未覆盖的默认值与完整语义用 ROS `GetResourceType`（`ResourceType` 传 `ALIYUN::WAF3::Instance`）或官方资源文档核对，不据摘录推断缺失细节。
