# 云监控（CloudMonitor）

云监控（CloudMonitor，产品代号 CMS）是针对阿里云资源和互联网应用进行监控的服务（[什么是云监控](https://help.aliyun.com/zh/cms/cloudmonitor-1-0/product-overview/what-is-cloudmonitor)）。在 ROS 模板中，本页覆盖三类相互独立的资源：指标命名空间（Namespace，官方文档亦称指标仓库）存储自定义监控数据；命名空间数据源只读查询已有指标仓库的信息；报警联系人（Contact）接收报警通知。三者没有必然依赖：创建命名空间不需要联系人，创建联系人也不需要命名空间，按业务需要分别选用。

## 核心选型

- **新建指标仓库存储自定义监控数据，随栈创建、随栈销毁**：用 `ALIYUN::CMS::Namespace`（创建型）。必填 `Namespace` 为仓库名称，仅允许小写字母、数字和连字符；名称创建后不允许更新，须在部署前定案。新建与复用的选择、存储时长规格、命名与更新限制见[创建与复用指标仓库](knowledge://clouds/aliyun/products/cms/namespace-lifecycle.md)。
- **读取已有指标仓库的信息（名称、存储规格、创建/修改时间）**：用 `DATASOURCE::CMS::Namespace`（只读数据源，不创建、不修改、不管理仓库）。查询目标必须实际存在——云上已有，或由同栈创建资源先行创建；同栈组合时必须表达先后依赖。依赖写法与刷新策略见[创建与复用指标仓库](knowledge://clouds/aliyun/products/cms/namespace-lifecycle.md)。
- **配置报警通知的接收对象（邮箱、短信、钉钉机器人或旺旺）**：用 `ALIYUN::CMS::Contact`（创建型）。`Channels`、`ContactName`、`Describe` 三个属性全部必填，通知渠道至少配置一项；邮箱、手机号须完成激活才生效。渠道配置、敏感参数处理与命名限制见[配置报警联系人](knowledge://clouds/aliyun/products/cms/alert-contact.md)。

## 关键约束与操作判断

- 两类创建资源的名称属性（`Namespace`、`ContactName`）均不允许更新：改名不是原地更新，需按更换资源评估，命名在部署前定案。
- 命名模式仅约束创建资源的 `Namespace`；官方对数据源查询名称的约束为「无」，不得把创建资源的模式检查套用到查询名称。
- 字段名不能跨资源类推：联系人与命名空间的描述字段名和必填性都不同，易错差异见[配置报警联系人](knowledge://clouds/aliyun/products/cms/alert-contact.md)。
- 三类资源 `Ref` 的返回值语义官方材料均未给出，不得凭字段名断言；需要导出名称且未指定引用写法时，优先使用已核实的 `Fn::GetAtt` 输出属性（`Namespace` 或 `ContactName`）。
- 本页约束按资源分别适用，不得推广为产品全局限制，也不得据此删除或改写模板中的其他非目标资源。通用模板结构、条件部署、内在函数与 Outputs 约定见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)，本页只记录 CMS 产品自身的约束。

## 未覆盖字段的查询入口

专题未覆盖的字段、取值语义或疑似版本差异：用 `aliyun_api_doc(product="ros", action="GetResourceType", detail="full")` 查询目标资源 schema，或 `aliyun_doc_search` 检索官方文档（ROS 传 `category_id=28850`）。摘录中被截断的枚举或描述不得推断补全；无法确认时如实说明，不臆造取值。

官方资源定义：[ALIYUN::CMS::Namespace](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cms-namespace)、[DATASOURCE::CMS::Namespace](https://help.aliyun.com/zh/ros/developer-reference/datasource-cms-namespace)、[ALIYUN::CMS::Contact](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cms-contact#concept-2517124)。
