# 查询 ECS 实例绑定的 RAM 角色

- ECS 免密调用云 API 前先查实例角色。`DescribeInstances` 的实例详情缺少角色字段，不能据此断言未绑定。
- 用 ECS `DescribeInstanceRamRole` 查询，`RegionId` 填实例所在地域，`InstanceIds` 传实例 ID 组成的 JSON 数组字符串。查当前绑定时不要按猜测的角色名过滤。
- 在 `InstanceRamRoleSets.InstanceRamRoleSet` 中按 `InstanceId` 逐台匹配。不要按顺序分配。目标行的 `RamRoleName` 有值表示已绑定，明确返回空字符串表示未绑定。缺少目标行或该字段时，绑定状态未知。
- 查询被拒绝时无法确认绑定，先核对账号与查询权限。结果不完整时检查地域和分页，必要时按目标 ID 单独复查。
- 已有角色先核对实际权限能否复用。确需新增或替换时，评估现有应用依赖和权限变化，取得确认后再操作，不能直接追加或改绑。

参考 [查询实例 RAM 角色](https://help.aliyun.com/zh/ecs/developer-reference/api-ecs-2014-05-26-describeinstanceramrole)、[授予实例 RAM 角色](https://help.aliyun.com/zh/ecs/developer-reference/api-ecs-2014-05-26-attachinstanceramrole)。
