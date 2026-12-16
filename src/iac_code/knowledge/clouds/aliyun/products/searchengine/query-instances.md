# 查询与输出引用（DATASOURCE::SearchEngine::Instances）

返回[产品入口](knowledge://clouds/aliyun/products/searchengine/searchengine.md)。本页承接「跨栈复用或盘点已有实例」与「输出要跟随最新实例状态」两支的查询定位、参数绑定、条件化与刷新排查；是否声明数据源按入口三分支判断，输入与输出清单以入口为准。完整字段与官方语义以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-searchengine-instances#concept-5dc1ec6)为准，缺项用该文档或 ROS `GetResourceType` 指定本类型复核，勿把其他产品页面的同名字段当本资源依据。仅编写查询模板、尚无实际返回时，按本页完成绑定与输出对照；实际返回后的接入放行按[实例列表基数与目标身份核对](knowledge://clouds/aliyun/products/searchengine/instance-list-target-identity.md)核对，静态模板不替代该核对。

## 查询定位与参数绑定

- 只按实例 ID 查询且未要求刷新时，资源 `Properties` 仅写 `InstanceId`；未要求的过滤项不写。
- 外部实例 ID 或资源组 ID 由调用方提供时，声明无 `Default` 的 `Type: String` 参数并经 `Ref` 绑定对应输入；无默认值就是必填的表达。参数缺值校验与 `Required` 元数据的区别见[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)「外部输入与参数元数据」；资源属性必填不自动转化为 `Required`。
- 三个输入 `InstanceId`、`ResourceGroupId`、`RefreshOptions` 官方类型均为 String，对应参数写 `Type: String`；输出 `InstanceIds`、`Instances` 是列表，不要据此把输入参数写成 Json 或列表类型，也不要把列表输出直接当单个实例 ID 传给下游。
- 数据源没有单实例标量输出（`InstanceId` 是输入不是输出）：下游要引用单个实例时，用已按[实例列表基数与目标身份核对](knowledge://clouds/aliyun/products/searchengine/instance-list-target-identity.md)确认的目标实例 ID（通常就是调用方传入的查询输入），不按下标从 `InstanceIds`/`Instances` 取项充当目标——官方未说明排序，下标不稳定。下游需要 `Outputs` 暴露查询结果时，使用资源返回属性，不用输入参数替代。
- `Properties` 键保持官方属性名，`Ref` 目标写实际提供该值的参数；不要把 `DATASOURCE::SearchEngine::Instances` 类型名或 `InstanceIds` 输出名误当作绑定目标，也不要把控制是否交付的开关参数或其他资源的输入绑到 `InstanceId`。两层同名会掩盖错位，回读时分别核对资源声明键、属性键与引用目标。
- 条件化查询时，先在 `Conditions` 定义开关条件，数据源与引用其结果的输出挂同一 `Condition`，避免资源未创建时输出取属性失败。
- 详情字段先定位到 `Instances` 列表项再核对，勿把整列表当单个实例；返回字段含义见官方资源文档返回数据说明。
- 不要把 `ALIYUN::SearchEngine::Instance` 的创建属性（如 `VpcId`、`VSwitchId`、`QrsSpec`）当查询过滤条件。
- 出现输入参数或输出引用错误时，先确认目标类型是本数据源还是 `ALIYUN::SearchEngine::Instance`，再逐项回读参数定义（类型、有无 `Default`、是否多出未要求的键）、绑定目标、参数命名与下游引用，检查是否误用另一资源的输入或输出。

## 创建与只读查询的返回属性对照

出现类型或输出属性报错时先确认目标类型，再核对各自支持的返回属性（[创建资源官方文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)、[数据源官方文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-searchengine-instances#concept-5dc1ec6)）：

- `ALIYUN::SearchEngine::Instance`：`Fn::GetAtt` 支持 `InstanceId`、`Endpoint`；`InstanceId` 是创建后的输出，连接地址只能取本资源的 `Endpoint`。
- `DATASOURCE::SearchEngine::Instances`：`Fn::GetAtt` 支持 `InstanceIds`、`Instances`；`InstanceId` 是可选输入不是输出，不返回 `Endpoint`，也不能变配。

两类属性名不可互换：不要把 `InstanceId` 当数据源输出名，也不要把 `InstanceIds` 当创建资源输出名。从列表取某一个实例 ID 须先按目标 ID 定位，见[实例列表基数与目标身份核对](knowledge://clouds/aliyun/products/searchengine/instance-list-target-identity.md)。

## 刷新与输出排查

查询结果反映查询时点的实例状态。排查「实例已变更但输出未变」先核对 `RefreshOptions` 是否按入口第 3 支改为 `Always`，再确认实例状态本身。刷新不是修复实例状态的手段，数据源也不能变配或修复实例。刷新不改变返回基数与目标身份判定，不能替代[实例列表基数与目标身份核对](knowledge://clouds/aliyun/products/searchengine/instance-list-target-identity.md)。修正过滤输入后何时可以重查、默认刷新策略下能否把旧返回当新证据，见该页「重查的前置条件与停止边界」。

## 易错边界

- 把类型名当作资源声明键，会让资源声明与 `Fn::GetAtt` 目标错位；引用前核对二者一致。局部表达式：`{ "Fn::GetAtt": ["<数据源逻辑ID>", "InstanceIds"] }`。
- 返回为空、单项或多项时的放行与停止条件，以及不得臆断的过滤组合、排序与空结果语义，见[实例列表基数与目标身份核对](knowledge://clouds/aliyun/products/searchengine/instance-list-target-identity.md)；跨栈接入前还须按[复用适用性判断](knowledge://clouds/aliyun/products/searchengine/reuse-instance-check.md)核对适用性。
