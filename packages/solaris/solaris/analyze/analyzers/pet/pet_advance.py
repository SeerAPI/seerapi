from sqlmodel import Session

from seerapi_models.common import SixAttributes
from seerapi_models.pet.pet_advance import AdvanceBaseStatORM, PetAdvanceORM

from ._general import BasePetAnalyzer


class PetAdvanceAnalyzer(BasePetAnalyzer):
    def analyze(self, session: Session) -> None:
        for pet_id, task in self.pet_advance_data.items():
            advance = task['advances']
            if advance is None or advance['race'] is None:
                raise ValueError(f'精灵 {pet_id} 的神谕觉醒缺少种族值配置')
            soulmarks = self.eid_to_soulmark_id_map.get(task['new_eff_id'])
            if not soulmarks:
                raise ValueError(f'精灵 {pet_id} 的神谕觉醒没有对应魂印')
            stats = SixAttributes.from_list(advance['race']['new_race'], hp_first=True)
            session.add(
                PetAdvanceORM(
                    id=task['id'],
                    pet_id=pet_id,
                    soulmark_id=soulmarks[0],
                    base_stats=AdvanceBaseStatORM(
                        **stats.model_dump(exclude={'total'})
                    ),
                )
            )
