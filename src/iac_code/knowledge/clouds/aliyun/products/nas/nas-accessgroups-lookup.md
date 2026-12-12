# 批量盘点既有 NAS 权限组

`DATASOURCE::NAS::AccessGroups` 用于只读批量查询既有权限组，适合盘点、授权审计和挂载影响面核对，并同时提供名称列表与详情列表。查询不会创建、修改或删除权限组，删除资源栈也不会删除被查询对象。返回[文件存储 NAS 主参考](knowledge://clouds/aliyun/products/nas/nas.md)。

## 何时采用

- 需要盘点多个权限组，或同时取得组名、网络类型、描述、规则数量与挂载点使用数量时，使用本数据源。只需把既有组名传给 `ALIYUN::NAS::MountTarget` 或 `ALIYUN::NAS::AccessRule` 时，用无默认值 String 参数即可，不必声明查询。
- 已知组名且只需单个权限组的五个顶层返回属性时，使用 `DATASOURCE::NAS::AccessGroup`，见[查询既有 NAS 权限组信息](knowledge://clouds/aliyun/products/nas/nas-accessgroup-lookup.md)。批量数据源即使传入名称筛选，仍返回两个列表，不替代单查接口。
- 需要新建权限组、调整规则或换绑挂载点时，使用对应 `ALIYUN` 资源；本查询不会执行这些变更。创建与授权依赖见[配置 NAS 客户端访问权限](knowledge://clouds/aliyun/products/nas/nas-access-control.md)。

## 筛选与刷新决策

依据[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-accessgroups)：

- `AccessGroupName` 是可选 String 名称筛选项，允许更新。省略时不按名称筛选；传入时按该权限组名称缩小查询范围。环境相关名称可由无默认值 String 参数提供。更新此值是更改查询筛选，不是重命名权限组。
- `RefreshOptions` 是可选 String，允许更新，有效值仅 `Never` 与 `Always`。`Never` 为默认值，更新资源栈时不重新查询，名称列表及详情可能停留在栈外增删权限组、调整规则或变更挂载点绑定之前的结果。
- `Always` 在更新资源栈时始终重新查询。盘点或审计需要反映栈外变化时显式选择 `Always`；它只改变更新栈时是否重查，不表示持续监控栈外变化，也不会修改权限组、规则或挂载点。

名称是否存在、实际命中对象及返回数量只能在云端查询后确认，离线检查不能代替这些验证。

## 局部模板与双列表引用

以下是盘点场景的 `Resources`/`Outputs` 局部片段，不是完整模板。`AccessGroupNameFilter` 须另行声明为无默认值 String 参数；不按名称筛选时省略 `Properties.AccessGroupName`。示例因审计需反映栈外变化而显式使用 `Always`，采用默认 `Never` 时可省略 `RefreshOptions`。

```json
{
  "Resources": {
    "ExistingAccessGroups": {
      "Type": "DATASOURCE::NAS::AccessGroups",
      "Properties": {
        "AccessGroupName": {"Ref": "AccessGroupNameFilter"},
        "RefreshOptions": "Always"
      }
    }
  },
  "Outputs": {
    "AccessGroupNames": {
      "Value": {"Fn::GetAtt": ["ExistingAccessGroups", "AccessGroupNames"]}
    },
    "AccessGroups": {
      "Value": {"Fn::GetAtt": ["ExistingAccessGroups", "AccessGroups"]}
    }
  }
}
```

`AccessGroupNames` 是权限组名称 List，`AccessGroups` 是权限组详情 List。两者是本数据源仅有的顶层 `Fn::GetAtt` 返回属性；不能把详情列表当作单个对象或字符串，也不能直接 `Fn::GetAtt` 读取 `AccessGroupType`、`RuleCount` 等详情元素字段。完整返回定义见[官方 Fn::GetAtt 说明](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-accessgroups#concept-fd8596c)。

## 详情如何支持核对

- `AccessGroupName` 与 `Description` 分别提供权限组名称和描述，用于识别对象与审计留档。
- `AccessGroupType` 标识权限组类型，取值为 `Vpc`（专有网络）或 `Classic`（经典网络）。换绑或盘点时应与 `ALIYUN::NAS::MountTarget` 的 `NetworkType` 核对，二者须匹配；该字段本身不证明网络可达、挂载点已绑定或客户端已获授权。
- `RuleCount` 是组内权限规则数量，`MountTargetCount` 是应用该组的挂载点数量，可用于授权审计及评估调整规则、换绑的影响面。二者都是 Integer 计数，不是规则或挂载点详情列表。

## 离线核对边界

- 核对数据源逻辑 ID 与两个 `Fn::GetAtt` 的第一项一致，第二项只使用 `AccessGroupNames` 或 `AccessGroups`，并保留列表语义。
- 数据源按条件启用时，引用其列表的输出或下游资源应采用一致条件，避免条件不成立时引用未创建的数据源。
- 离线只能核对模板结构、引用表达式与返回属性名是否合法，不能验证云端命中情况、列表内容、计数值、网络类型是否匹配或实际访问权限。
