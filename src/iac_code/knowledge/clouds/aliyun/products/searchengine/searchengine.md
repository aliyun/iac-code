# 开放搜索向量检索版/召回引擎版（SearchEngine）

阿里云 OpenSearch 托管在线检索服务：向量检索版支持倒排与向量混合搜索，适合图搜、音视频搜索、推荐、问答；召回引擎版面向大规模文本召回，支持 SQL 查询、实时更新与索引压缩降本，适合耗时、时效与成本敏感的业务（[产品简介](https://help.aliyun.com/zh/open-search/what-is-opensearch-1/)、[召回引擎版](https://help.aliyun.com/zh/open-search/retrieval-engine-edition/)）。实例部署在 VPC 内，应用经连接地址 `Endpoint` 访问。已核实约束可直接引用；缺项、截断或冲突时按[资源资料核对](knowledge://clouds/aliyun/products/searchengine/verify-resource-evidence.md)查证，未核实项不写成约束。

## 资源选型与创建要点

- 新建并由栈管理实例：`ALIYUN::SearchEngine::Instance`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)）。必填 `Properties` 十项（已核实）：`ChargeType`、`Password`、`QrsNum`、`QrsSpec`、`SearcherDocSize`、`SearcherNum`、`SearcherSpec`、`UserName`、`VpcId`、`VSwitchId`；其他部署模式的条件必选项查官方定义。`QrsNum`、`SearcherNum`、`SearcherDocSize` 为整数（参数 `Type: Number`），其余 String。交换机须属于 `VpcId` 指定的 VPC，实例资源不建网。输出经 `Fn::GetAtt` 取 `InstanceId`、`Endpoint`，不用 `Ref` 资源自身。仅同栈建网、账号口令字符规则、条件化交付或点名完整计费枚举/排序时读[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)。
- 只读查询已有实例、不接管生命周期：`DATASOURCE::SearchEngine::Instances`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-searchengine-instances#concept-5dc1ec6)）。无必填属性；可选输入仅 `InstanceId`、`ResourceGroupId`、`RefreshOptions`；`InstanceId` 是输入不是输出，只读返回 `InstanceIds`、`Instances`，不含 `Endpoint`，也不能变配。返回属性经 `Fn::GetAtt` 读取而非 `Ref` 自身。仅数据源分支读[查询与输出引用](knowledge://clouds/aliyun/products/searchengine/query-instances.md)。
- 「向量检索版/召回引擎版」是产品版本描述，schema 无版本选择属性（已核实）；落实版本或规格前核对官方定义，勿发明字段。

## 是否声明数据源

| 场景 | 结论 |
| --- | --- |
| 同栈新建后引用 | 不声明数据源，直接 `Fn::GetAtt` 本栈实例输出。 |
| 跨栈复用或盘点已有实例 | 声明数据源，按 `InstanceId` 或 `ResourceGroupId` 查询；查到不等于适合复用，先按[复用适用性判断](knowledge://clouds/aliyun/products/searchengine/reuse-instance-check.md)核对再接入。 |
| 输出必须跟随最新实例状态 | 仅此时把 `RefreshOptions` 从默认 `Never` 改为 `Always`；输出未变排查见[查询与输出引用](knowledge://clouds/aliyun/products/searchengine/query-instances.md)。 |

## 关键约束与生效条件

- 计费简判：新建 `ChargeType` 只按官方取值核对，属性表只列 `Postpay`（后付费/按量付费）；调用方给定直接绑定，自填用 `Postpay`，不把其他计费模式当可选。官方取值不等于调用方指定的参数限制，未点名不自加 `AllowedValues`；点名完整枚举/排序时读[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)「计费方式」。既有实例改计费或创建属性不承诺原地生效，先按[配置迁移](knowledge://clouds/aliyun/products/searchengine/migrate-instance-config.md)核实替换/删除后果，再选迁移或保持模板不动。
- 容量定稿：容量已给定直接绑定回读，自定数值才读[容量归位与定稿](knowledge://clouds/aliyun/products/searchengine/create-capacity-finalization.md)。
- 参数绑定：外部输入逐项 `Ref` 无 `Default` 参数；逻辑 ID 与专用参数名以调用方点名为准，不从类型名或输出名反推，未点名按调用方命名规则；点名专用参数的属性只 `Ref` 该参数、不另设参数；下游 `Ref`/`Fn::GetAtt` 指向同一逻辑 ID；口令经 `NoEcho: true` 传入，未点名不补 `Required`；输出取资源返回属性，不用输入参数替代，勿混用另一资源输入/输出。回读属性键、`Ref` 目标与参数类型。
