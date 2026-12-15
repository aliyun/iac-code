# 查询与输出引用（DATASOURCE::SearchEngine::Instances）

返回[产品入口](knowledge://clouds/aliyun/products/searchengine/searchengine.md)。本页承接「跨栈复用或盘点已有实例」与「输出必须跟随最新实例状态」两支的查询定位、参数绑定、条件化与刷新排查；是否声明数据源只按入口三分支判断，输入与输出清单也以入口为准。复用核对见[复用适用性判断](knowledge://clouds/aliyun/products/searchengine/reuse-instance-check.md)，新建见[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)，改配置见[配置迁移](knowledge://clouds/aliyun/products/searchengine/migrate-instance-config.md)。完整字段与官方语义以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-searchengine-instances#concept-5dc1ec6)为准，缺项用该文档或 ROS `GetResourceType` 指定本类型复核，勿把其他产品页面的同名字段当本资源依据。

## 查询定位与参数绑定

- 只按实例 ID 查询且未要求刷新时，资源 `Properties` 仅写 `InstanceId`；未要求的过滤项不写。
- 外部实例 ID 或资源组 ID 由调用方提供时，声明 `Type: String` 参数并经 `Ref` 绑定对应输入；调用方要求「必须提供」但不点名 `Required` 字段时，省略 `Default` 即可，仅明确要求参数定义包含 `Required` 时才写（`Required` 只在前端体现必填提示，缺值报错由无 `Default` 保证，[ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 绑定外部实例 ID 或资源组 ID 时，`Properties` 键保持官方属性名，`Ref` 目标写实际提供该值的参数；不要把 `DATASOURCE::SearchEngine::Instances` 类型名或 `InstanceIds` 输出名误当作绑定目标。两层同名会掩盖错位，回读时分别核对资源声明键、属性键与引用目标。
- 条件化查询时，先在 `Conditions` 定义开关条件，数据源与引用其结果的输出挂同一 `Condition`，避免资源未创建时输出取属性失败。
- 详情字段先定位到 `Instances` 列表项再核对，勿把整列表当单个实例；返回字段含义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-searchengine-instances#concept-5dc1ec6)返回数据说明。
- 不要把 `ALIYUN::SearchEngine::Instance` 的创建属性（如 `VpcId`、`VSwitchId`、`QrsSpec`）当查询过滤条件。
- 出现输入参数或输出引用错误时，先确认目标类型是本数据源还是 `ALIYUN::SearchEngine::Instance`，再逐项回读调用方的明确绑定、参数命名与下游引用，检查是否误用另一资源的输入或输出。

## 刷新与输出排查

查询结果反映查询时点的实例状态。排查「实例已变更但输出未变」先核对 `RefreshOptions` 是否按入口第 3 支改为 `Always`，再确认实例状态本身。刷新不是修复实例状态的手段，数据源也不能变配或修复实例。

## 易错边界

- 把 `DATASOURCE::SearchEngine::Instances` 类型名当作资源声明键，会让资源声明与 `Fn::GetAtt` 目标错位；引用前核对二者一致。
- 本数据源返回字段未列出 `Endpoint`，不要用 ID 列表替代连接地址；需要连接地址时引用实例资源的 `Endpoint` 输出。
