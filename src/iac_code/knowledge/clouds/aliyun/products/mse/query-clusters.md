# 查询与复用 MSE 集群

`DATASOURCE::MSE::Clusters` 用于查询注册配置中心集群列表，适合按别名发现既有集群，或把查询结果交给模板输出和其他资源。它只读、不创建；需要新集群时使用[规划与创建 MSE 集群](knowledge://clouds/aliyun/products/mse/create-cluster.md)中的 `ALIYUN::MSE::Cluster`。资源语义和返回属性见[`DATASOURCE::MSE::Clusters` 官方资源页](https://help.aliyun.com/zh/ros/developer-reference/datasource-mse-clusters#concept-a900189)。

## 复用既有资源还是同栈创建

- **复用既有集群：**直接使用数据源。已知别名时设置 `Properties.ClusterAliasName` 缩小结果；不设置过滤条件时按数据源定义查询，不能把返回结果默认当成某一个集群。
- **只读取同栈新建集群自身属性：**直接对 `ALIYUN::MSE::Cluster` 使用 `Fn::GetAtt`，例如读取 `ClusterId`、`AclId` 或地址输出，无需增加一次列表查询。
- **同栈创建后仍需列表查询：**同时声明创建资源和数据源，并建立创建到查询的依赖。两种资源没有固有依赖，仅把它们写在同一模板中不足以保证查询顺序。

## 同栈查询的依赖选择

**别名过滤可引用新建集群时**，让数据源的 `ClusterAliasName` 引用集群输出，既传入过滤值又形成隐式依赖：

```json
{"Fn::GetAtt": ["<已声明的集群逻辑ID>", "ClusterAliasName"]}
```

**不按别名过滤，或过滤值与新建集群没有引用关系时**，在数据源资源上声明显式依赖：

```json
"DependsOn": "<已声明的集群逻辑ID>"
```

`DependsOn` 与 `Properties` 同属资源定义层级，不要放入 `Properties`。仅设置相同别名字符串不会建立资源引用；刷新策略也不能替代创建顺序。只查询外部既有集群时，不要编写指向未声明资源的依赖。

## 过滤、刷新与结果消费

- `ClusterAliasName` 为可选过滤条件。[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/datasource-mse-clusters#concept-a900189)明确说明支持模糊匹配，因此别名条件不是唯一性约束；即使同栈集群使用同一别名，也可能返回其他匹配项。
- `RefreshOptions` 控制**更新栈时**的刷新策略，可取 `Never` 或 `Always`：`Never` 更新栈时不刷新，`Always` 更新栈时刷新。需要下游在更新栈时重新获取列表才选择 `Always`；默认值及目标环境支持情况以当前 schema 为准，不要把创建时的查询行为与更新时的刷新混为一谈。
- `ClusterIds` 和 `Clusters` 均为 `Fn::GetAtt` 可获取的列表，分别是集群 ID 列表和详情列表。调用方应处理零个、一个或多个结果，不能未经验证固定取第一项，也不能把别名直接当作集群 ID。
- 消费 `Clusters` 列表项或数据源的 `Ref` 返回值前，应在[官方返回结构](https://help.aliyun.com/zh/ros/developer-reference/datasource-mse-clusters#concept-a900189)或当前 schema 核对定义；不要把创建资源的全部输出直接当作列表项结构，也不要从其他 MSE API/SDK 字段猜测。

按环境条件决定是否查询时，在数据源资源上设置相应的 `Condition`。若输出引用该数据源的 `ClusterIds` 或 `Clusters`，输出也采用相同条件，避免跳过分支后仍保留无效的结果引用。

## 空结果与旧结果排查

1. 先核对 `ClusterAliasName` 和实际查询范围；非空结果仍需检查是否包含多个匹配项。
2. 同栈新建后查询时，检查属性引用或 `DependsOn` 是否真正存在；增加查询次数不能替代依赖。
3. 更新栈后仍读取旧结果时，检查 `RefreshOptions` 是否需要设为 `Always`。
4. 空列表与查询调用失败是不同结果。不要把空列表直接解释为同栈集群创建失败，也不要把非空列表默认当成唯一匹配；权限或查询错误应按实际错误处理，数据源只读，重复查询不会创建缺失的集群。
