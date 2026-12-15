# 云监控（CloudMonitor）

云监控（CloudMonitor，产品代号 CMS）是针对阿里云资源和互联网应用进行监控的服务（[什么是云监控](https://help.aliyun.com/zh/cms/cloudmonitor-1-0/product-overview/what-is-cloudmonitor)）。自定义监控数据按指标命名空间（Namespace，又称指标仓库）归集存储：仓库创建后才能向其写入与查询指标。在原生 ROS 模板中，本页覆盖 `ALIYUN::CMS::Namespace`（创建仓库）与 `DATASOURCE::CMS::Namespace`（按名称查询已有仓库）的选型与关键约束。

## 核心选型：新建还是复用仓库

- **需要新的自定义监控仓库**：用创建型资源 `ALIYUN::CMS::Namespace`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cms-namespace)），由它负责仓库生命周期；名称须符合官方字符模式，可按需指定数据存储时长规格。命名校验、规格选择与输出引用见[创建指标仓库并选择存储时长](knowledge://clouds/aliyun/products/cms/namespace-create.md)。
- **仓库已在云上存在（栈外已有），只需读取名称、描述、存储规格或创建/修改时间**：只用 `DATASOURCE::CMS::Namespace`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-cms-namespace)）按名称查询复用。数据源只读，不创建、不修改、不管理仓库，名称由调用方提供并保证真实存在。见[查询与复用已有指标仓库](knowledge://clouds/aliyun/products/cms/namespace-query.md)。
- **同一栈内先创建、后查询**：两类资源组合使用，创建资源负责生命周期，数据源把已创建仓库的信息暴露给输出或其他资源；数据源必须通过内在引用或 `DependsOn` 依赖创建资源，否则查询可能先于创建执行而查不到仓库。三种依赖场景的写法见[查询与复用已有指标仓库](knowledge://clouds/aliyun/products/cms/namespace-query.md)。

## 关键约束与操作判断

- 名称字符模式只在创建资源的官方定义中给出；数据源的 `Namespace` 属性未列出该模式，不要把创建侧的命名校验类推到查询名称，具体模式与校验对象见创建专题。
- `Specification`（创建侧）与 `RefreshOptions`（查询侧）都是可选的有限枚举，部分取值语义与省略时的默认值在官方摘录中被截断：配置前按对应专题指引核对官方定义，不得按规格名推断存储天数，也不依赖未经核实的默认行为。
- 两类资源的 `Ref` 返回值语义在官方材料中均未给出，不要凭字段名或示例用法断言其结果；需要仓库名称、存储规格等信息时优先使用已核实的 `Fn::GetAtt` 输出属性（列表见各专题），确需 `Ref` 时查官方资源定义确认。
- 可选属性不主动补齐：业务未要求时不写入 `Description`、`Specification`、`RefreshOptions`；业务以文字明确指定的规格或模式，即使等于服务默认值也要显式落到对应属性。

## 字段查询入口

- 本页与专题已核实的必填项、取值约束与输出属性可直接采用。
- 未覆盖的字段、条件必选项、默认值、被截断的语义或疑似版本差异：查对应官方资源定义，或用 `aliyun_api_doc(product="ros", action="GetResourceType", detail="full")` 获取目标资源完整 schema，检索官方文档用 `aliyun_doc_search`（ROS 传 `category_id=28850`）。无法确认时如实说明，不臆造取值。
- 环境中无法执行云端 `ValidateTemplate` 时，只做离线静态核对，并只声明完成离线核对，不宣称云端校验或部署通过。
